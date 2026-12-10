/**
 * Controla un botón toggle que abre y cierra un modal moderno con calculadora
 * usando Shadow DOM, transiciones suaves y limpieza explícita de memoria.
 */
export class CalculatorModalToggle {
    /**
     * @param {string | Element} triggerSelectorOrEl - Selector CSS o elemento del botón toggle.
     * @param {Object} [options]
     * @param {number} [options.transitionMs=220] - Duración de la transición en milisegundos.
     * @param {string} [options.title='Calculadora'] - Título del modal.
     */
    constructor(triggerSelectorOrEl, options = {}) {
        this.trigger =
            typeof triggerSelectorOrEl === 'string'
                ? document.querySelector(triggerSelectorOrEl)
                : triggerSelectorOrEl;

        if (!this.trigger) {
            throw new Error(
                `CalculatorModalToggle: no se encontró el elemento "${triggerSelectorOrEl}".`
            );
        }

        this.transitionMs = options.transitionMs ?? 220;
        this.title = options.title ?? 'Calculadora';

        this._isOpen = false;
        this._isClosing = false;
        this._closeTimer = null;
        this._abortController = new AbortController();
        this._shadowAbortController = new AbortController();

        this._expression = '';
        this._result = '0';

        this._host = null;
        this._shadow = null;
        this._backdrop = null;
        this._dialog = null;
        this._displayExpr = null;
        this._displayVal = null;

        this.trigger.setAttribute('aria-haspopup', 'dialog');
        this.trigger.setAttribute('aria-expanded', 'false');

        this._bindTriggerEvents();
    }

    get isOpen() {
        return this._isOpen;
    }

    open() {
        if (this._isOpen && !this._isClosing) return;

        if (this._closeTimer) {
            clearTimeout(this._closeTimer);
            this._closeTimer = null;
        }

        if (!this._host) {
            this._mountModal();
        }

        this._isOpen = true;
        this._isClosing = false;
        this.trigger.setAttribute('aria-expanded', 'true');

        this._host.hidden = false;
        // Doble rAF garantiza que el navegador pinte el estado inicial antes de animar
        requestAnimationFrame(() => {
            requestAnimationFrame(() => {
                if (!this._backdrop || !this._dialog || !this._isOpen || this._isClosing) return;
                this._backdrop.dataset.open = 'true';
                this._dialog.dataset.open = 'true';
                const clearBtn = this._shadow?.querySelector('[data-action="clear"]');
                clearBtn?.focus({ preventScroll: true });
            });
        });
    }

    close() {
        if (!this._isOpen || this._isClosing || !this._host) return;

        this._isClosing = true;
        this.trigger.setAttribute('aria-expanded', 'false');

        this._backdrop.dataset.open = 'false';
        this._dialog.dataset.open = 'false';

        const finishClose = () => {
            if (this._closeTimer) {
                clearTimeout(this._closeTimer);
                this._closeTimer = null;
            }
            if (!this._isClosing) return;

            this._isOpen = false;
            this._isClosing = false;
            if (this._host) {
                this._host.hidden = true;
            }
            this.trigger?.focus({ preventScroll: true });
        };

        const onTransitionEnd = (event) => {
            if (event.target === this._dialog && event.propertyName === 'transform') {
                this._dialog.removeEventListener('transitionend', onTransitionEnd);
                finishClose();
            }
        };

        this._dialog.addEventListener('transitionend', onTransitionEnd);
        this._closeTimer = setTimeout(() => {
            this._dialog?.removeEventListener('transitionend', onTransitionEnd);
            finishClose();
        }, this.transitionMs + 80);
    }

    toggle() {
        if (this._isOpen && !this._isClosing) {
            this.close();
        } else {
            this.open();
        }
    }

    /**
     * Limpia listeners, temporizadores y elimina el nodo del DOM.
     */
    destroy() {
        if (this._closeTimer) {
            clearTimeout(this._closeTimer);
            this._closeTimer = null;
        }

        this._abortController.abort();
        this._shadowAbortController.abort();

        if (this._host && this._host.parentNode) {
            this._host.parentNode.removeChild(this._host);
        }

        this.trigger?.removeAttribute('aria-expanded');
        this.trigger?.removeAttribute('aria-haspopup');

        this._host = null;
        this._shadow = null;
        this._backdrop = null;
        this._dialog = null;
        this._displayExpr = null;
        this._displayVal = null;
        this.trigger = null;
        this._isOpen = false;
        this._isClosing = false;
    }

    _bindTriggerEvents() {
        const { signal } = this._abortController;

        this.trigger.addEventListener(
            'click',
            (event) => {
                event.preventDefault();
                this.toggle();
            },
            { signal }
        );

        document.addEventListener(
            'keydown',
            (event) => {
                if (event.key === 'Escape' && this._isOpen && !this._isClosing) {
                    event.preventDefault();
                    this.close();
                }
            },
            { signal }
        );
    }

    _mountModal() {
        this._shadowAbortController = new AbortController();
        const { signal } = this._shadowAbortController;

        const host = document.createElement('div');
        host.setAttribute('data-calculator-modal-host', '');
        host.hidden = true;

        const shadow = host.attachShadow({ mode: 'open' });
        const ms = this.transitionMs;

        shadow.innerHTML = `
            <style>
                :host {
                    all: initial;
                    position: fixed;
                    inset: 0;
                    z-index: 1085;
                    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
                }
                :host([hidden]) {
                    display: none;
                }
                .backdrop {
                    position: fixed;
                    inset: 0;
                    display: grid;
                    place-items: center;
                    padding: 1rem;
                    background: rgba(15, 23, 42, 0.45);
                    backdrop-filter: blur(4px);
                    opacity: 0;
                    transition: opacity ${ms}ms cubic-bezier(0.22, 1, 0.36, 1);
                }
                .backdrop[data-open="true"] {
                    opacity: 1;
                }
                .dialog {
                    width: 100%;
                    max-width: 340px;
                    background: #ffffff;
                    color: #0f172a;
                    border-radius: 16px;
                    box-shadow: 0 24px 48px -12px rgba(15, 23, 42, 0.28);
                    border: 2px solid #ffc107;
                    overflow: hidden;
                    opacity: 0;
                    transform: translateY(14px) scale(0.97);
                    transition:
                        opacity ${ms}ms cubic-bezier(0.22, 1, 0.36, 1),
                        transform ${ms}ms cubic-bezier(0.22, 1, 0.36, 1);
                    will-change: transform, opacity;
                }
                .dialog[data-open="true"] {
                    opacity: 1;
                    transform: translateY(0) scale(1);
                }
                .header {
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    padding: 0.85rem 1.1rem;
                    border-bottom: 1px solid #e2e8f0;
                    font-weight: 600;
                    font-size: 0.95rem;
                }
                .close-btn {
                    border: none;
                    background: #f1f5f9;
                    color: #334155;
                    width: 30px;
                    height: 30px;
                    border-radius: 8px;
                    cursor: pointer;
                    font-size: 1.1rem;
                    line-height: 1;
                    transition: background-color 140ms ease;
                }
                .close-btn:hover {
                    background: #e2e8f0;
                }
                .display {
                    padding: 0.85rem 1.1rem;
                    background: #f8fafc;
                    border-bottom: 1px solid #e2e8f0;
                    text-align: right;
                }
                .expr {
                    min-height: 1.2rem;
                    font-size: 0.82rem;
                    color: #64748b;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }
                .value {
                    margin-top: 0.2rem;
                    font-size: 1.85rem;
                    font-weight: 700;
                    color: #0f172a;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }
                .keys {
                    display: grid;
                    grid-template-columns: repeat(4, 1fr);
                    gap: 0.5rem;
                    padding: 1rem;
                }
                button.key {
                    height: 46px;
                    border: 1px solid #e2e8f0;
                    border-radius: 10px;
                    background: #ffffff;
                    color: #0f172a;
                    font-size: 1rem;
                    font-weight: 600;
                    cursor: pointer;
                    touch-action: manipulation;
                    transition: background-color 120ms ease, transform 90ms ease;
                }
                button.key:hover {
                    background: #f1f5f9;
                }
                button.key:active {
                    transform: scale(0.96);
                }
                button.op {
                    background: #eff6ff;
                    color: #1d4ed8;
                    border-color: #dbeafe;
                }
                button.op:hover {
                    background: #dbeafe;
                }
                button.eq {
                    background: #0f172a;
                    color: #ffffff;
                    border-color: #0f172a;
                }
                button.eq:hover {
                    background: #1e293b;
                }
                button.span-2 {
                    grid-column: span 2;
                }
                @media (prefers-reduced-motion: reduce) {
                    .backdrop, .dialog, button.key {
                        transition-duration: 1ms !important;
                    }
                }
            </style>
            <div class="backdrop" data-role="backdrop" part="backdrop">
                <div class="dialog" role="dialog" aria-modal="true" aria-label="${this._escapeHtml(this.title)}" data-role="dialog">
                    <div class="header">
                        <span>${this._escapeHtml(this.title)}</span>
                        <button type="button" class="close-btn" data-action="close" aria-label="Cerrar calculadora">&times;</button>
                    </div>
                    <div class="display">
                        <div class="expr" data-role="expr"></div>
                        <div class="value" data-role="val">${this._escapeHtml(this._result)}</div>
                    </div>
                    <div class="keys" data-role="keys">
                        <button title="Borrar todo" type="button" class="key op span-2" data-action="clear">C</button>
                        <button title="Borrar ultimo" type="button" class="key op" data-action="backspace">&larr;</button>
                        <button title="Dividir" type="button" class="key op" data-value="/">&divide;</button>

                        <button type="button" class="key" data-value="7">7</button>
                        <button type="button" class="key" data-value="8">8</button>
                        <button type="button" class="key" data-value="9">9</button>
                        <button title="Multiplicar" type="button" class="key op" data-value="*">&times;</button>

                        <button type="button" class="key" data-value="4">4</button>
                        <button type="button" class="key" data-value="5">5</button>
                        <button type="button" class="key" data-value="6">6</button>
                        <button title="Restar" type="button" class="key op" data-value="-">&minus;</button>

                        <button type="button" class="key" data-value="1">1</button>
                        <button type="button" class="key" data-value="2">2</button>
                        <button type="button" class="key" data-value="3">3</button>
                        <button title="Sumar" type="button" class="key op" data-value="+">+</button>

                        <button type="button" class="key span-2" data-value="0">0</button>
                        <button type="button" class="key" data-value=".">.</button>
                        <button title="Calcular" type="button" class="key eq" data-action="equals">=</button>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(host);

        this._host = host;
        this._shadow = shadow;
        this._backdrop = shadow.querySelector('[data-role="backdrop"]');
        this._dialog = shadow.querySelector('[data-role="dialog"]');
        this._displayExpr = shadow.querySelector('[data-role="expr"]');
        this._displayVal = shadow.querySelector('[data-role="val"]');

        this._backdrop.addEventListener(
            'click',
            (event) => {
                if (event.target === this._backdrop) {
                    this.close();
                }
            },
            { signal }
        );

        const keysContainer = shadow.querySelector('[data-role="keys"]');
        keysContainer.addEventListener(
            'click',
            (event) => {
                const btn = event.target.closest('button');
                if (!btn) return;

                const action = btn.dataset.action;
                if (action === 'close') {
                    this.close();
                    return;
                }
                if (action === 'clear') {
                    this._clear();
                    return;
                }
                if (action === 'backspace') {
                    this._backspace();
                    return;
                }
                if (action === 'equals') {
                    this._evaluate();
                    return;
                }
                if (btn.dataset.value !== undefined) {
                    this._appendToken(btn.dataset.value);
                }
            },
            { signal }
        );

        shadow.querySelector('[data-action="close"]').addEventListener(
            'click',
            () => this.close(),
            { signal }
        );
    }

    _appendToken(token) {
        const operators = new Set(['+', '-', '*', '/']);
        const lastChar = this._expression.slice(-1);

        if (token === '.' && lastChar === '.') return;
        if (operators.has(token) && (!this._expression || operators.has(lastChar))) {
            if (token === '-' && !this._expression) {
                this._expression = '-';
                this._syncDisplay();
            }
            return;
        }

        this._expression += token;
        this._syncDisplay();
    }

    _backspace() {
        this._expression = this._expression.slice(0, -1);
        this._syncDisplay();
    }

    _clear() {
        this._expression = '';
        this._result = '0';
        this._syncDisplay();
    }

    /**
     * Parser aritmético seguro (+, -, *, /) sin usar eval() ni new Function().
     */
    _evaluate() {
        if (!this._expression) return;
        try {
            const value = this._computeSafeExpression(this._expression);
            if (!Number.isFinite(value)) {
                this._result = 'Error';
            } else {
                const rounded = Math.round((value + Number.EPSILON) * 1e10) / 1e10;
                this._result = String(rounded);
                this._expression = this._result;
            }
        } catch {
            this._result = 'Error';
            this._expression = '';
        }
        this._syncDisplay(true);
    }

    _computeSafeExpression(expr) {
        const tokens = expr.match(/(\d+(?:\.\d+)?|[+\-*/])/g);
        if (!tokens) throw new Error('Expresión vacía');

        const values = [];
        const ops = [];
        const precedence = { '+': 1, '-': 1, '*': 2, '/': 2 };

        const applyTopOp = () => {
            const op = ops.pop();
            const b = values.pop();
            const a = values.pop();
            if (a === undefined || b === undefined) throw new Error('Expresión inválida');
            if (op === '+') values.push(a + b);
            else if (op === '-') values.push(a - b);
            else if (op === '*') values.push(a * b);
            else if (op === '/') values.push(b === 0 ? NaN : a / b);
        };

        for (let i = 0; i < tokens.length; i++) {
            const tok = tokens[i];
            if (/^\d+(?:\.\d+)?$/.test(tok)) {
                values.push(parseFloat(tok));
            } else if (precedence[tok]) {
                // Soporta signo negativo unario al inicio o tras otro operador
                if (tok === '-' && (i === 0 || precedence[tokens[i - 1]])) {
                    const next = tokens[i + 1];
                    if (!next || !/^\d+(?:\.\d+)?$/.test(next)) throw new Error('Signo inválido');
                    values.push(-parseFloat(next));
                    i++;
                    continue;
                }
                while (ops.length && precedence[ops[ops.length - 1]] >= precedence[tok]) {
                    applyTopOp();
                }
                ops.push(tok);
            } else {
                throw new Error('Token no permitido');
            }
        }

        while (ops.length) {
            applyTopOp();
        }

        if (values.length !== 1 || ops.length !== 0) throw new Error('Expresión incompleta');
        return values[0];
    }

    _syncDisplay(keepExprAsHistory = false) {
        if (!this._displayVal || !this._displayExpr) return;
        this._displayVal.textContent = this._result;
        if (!keepExprAsHistory) {
            this._displayVal.textContent = this._expression || this._result;
            this._displayExpr.textContent = '';
        } else {
            this._displayExpr.textContent = '=';
        }
    }

    _escapeHtml(str) {
        return String(str)
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;');
    }
}
/**
 * @file RadioPanelController.js
 * Controlador de radios tipo "toggle" (seleccionable / deseleccionable)
 * que muestra u oculta uno o varios paneles/tarjetas asociados.
 */
export class RadioPanelController {
  /**
   * @param {Object} options
   * @param {string} [options.radioSelector='.toggle-panel-products']
   * @param {string} [options.panelSelector='.panel-products']
   * @param {string} [options.relationAttribute='data-producto-grupo-id'] Atributo en los paneles/cards (fallback a data-relation)
   * @param {boolean} [options.useHidden=true] Usa atributo hidden o display none
   * @param {ParentNode} [options.scope=document]
   */
  constructor({
    radioSelector = '.toggle-panel-products',
    panelSelector = '.panel-products',
    relationAttribute = 'data-producto-grupo-id',
    useHidden = true,
    scope = document,
  } = {}) {
    if (!radioSelector?.trim()) {
      throw new TypeError('radioSelector debe ser un selector válido');
    }
    if (!panelSelector?.trim()) {
      throw new TypeError('panelSelector debe ser un selector válido');
    }

    this.radioSelector = radioSelector;
    this.panelSelector = panelSelector;
    this.relationAttribute = relationAttribute;
    this.useHidden = useHidden;
    this.scope = scope;

    /** @type {HTMLInputElement[]} */
    this._radios = [];

    /** @type {Map<string, HTMLElement[]>} */
    this._panelMap = new Map();

    /** @type {Map<string, HTMLInputElement>} */
    this._lastChecked = new Map();

    this._abortController = null;
    this._initialized = false;
  }

  init() {
    if (this._initialized) return this;

    this._abortController = new AbortController();
    this.refresh();

    this.scope.addEventListener('click', this._handleClick, {
      signal: this._abortController.signal,
    });

    this._initialized = true;
    return this;
  }

  refresh() {
    this._radios = Array.from(this.scope.querySelectorAll(this.radioSelector));
    this._panelMap.clear();

    const panels = this.scope.querySelectorAll(this.panelSelector);
    panels.forEach((panel) => {
      const rawKey =
        panel.getAttribute(this.relationAttribute) ??
        panel.dataset.relation ??
        '';
      const key = String(rawKey).trim();
      if (!key) return;

      const list = this._panelMap.get(key) ?? [];
      list.push(panel);
      this._panelMap.set(key, list);
    });

    // Sincronizar último radio marcado si viene checked desde el servidor
    this._lastChecked.clear();
    this._radios.forEach((radio) => {
      if (radio.checked) {
        const group = radio.name || '__default__';
        this._lastChecked.set(group, radio);
      }
    });

    this.sync();
    return this;
  }

  sync() {
    const groups = new Set(this._radios.map((r) => r.name || '__default__'));
    groups.forEach((group) => this._syncGroup(group));
    return this;
  }

  _handleClick = (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;

    const radio = target.closest(this.radioSelector);
    if (!radio || !this.scope.contains(radio)) return;

    const group = radio.name || '__default__';
    const last = this._lastChecked.get(group);

    // Si vuelve a hacer click en el mismo → deseleccionar
    if (last === radio) {
      radio.checked = false;
      this._lastChecked.delete(group);
    } else {
      this._radios
        .filter((r) => (r.name || '__default__') === group)
        .forEach((r) => {
          r.checked = r === radio;
        });
      this._lastChecked.set(group, radio);
    }

    this._syncGroup(group);
  };

  _syncGroup(groupName) {
    const radios = this._radios.filter(
      (r) => (r.name || '__default__') === groupName
    );
    const selected = radios.find((r) => r.checked);

    // Recolectar todos los paneles asociados a este grupo de radios
    const allPanelsInGroup = [];
    radios.forEach((radio) => {
      const key = String(radio.dataset.relation ?? '').trim();
      const panels = this._panelMap.get(key) ?? [];
      allPanelsInGroup.push(...panels);
    });

    // Caso 1: ninguno seleccionado → mostrar todos los paneles del grupo
    if (!selected) {
      allPanelsInGroup.forEach((panel) => this._show(panel));
      return;
    }

    // Caso 2: uno seleccionado → mostrar solo los de su relation y ocultar los demás
    const selectedKey = String(selected.dataset.relation ?? '').trim();
    const allowedPanels = new Set(this._panelMap.get(selectedKey) ?? []);

    allPanelsInGroup.forEach((panel) => {
      if (allowedPanels.has(panel)) {
        this._show(panel);
      } else {
        this._hide(panel);
      }
    });
  }

  _show(panel) {
    if (this.useHidden) {
      panel.hidden = false;
    } else {
      panel.style.display = '';
    }
  }

  _hide(panel) {
    if (this.useHidden) {
      panel.hidden = true;
    } else {
      panel.style.display = 'none';
    }
  }

  destroy() {
    this._abortController?.abort();
    this._abortController = null;
    this._radios = [];
    this._panelMap.clear();
    this._lastChecked.clear();
    this._initialized = false;
  }
}
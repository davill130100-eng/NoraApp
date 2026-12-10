const COP_CONFIG = Object.freeze({
  currency: "COP",
  locale: "es-CO",
  denominations: Object.freeze([100000, 50000, 20000, 10000, 5000, 2000, 1000, 500, 200, 100, 50]),
  quickAmounts: Object.freeze([10000, 20000, 50000, 100000])
});

const COP_FORMATTER = new Intl.NumberFormat(COP_CONFIG.locale, {
  style: "currency",
  currency: COP_CONFIG.currency,
  minimumFractionDigits: 0,
  maximumFractionDigits: 0
});

export class ChangeCalculator {
  /**
   * @param {string} triggerSelector - Selector del botón que abre el modal (ej. '#calc-dialog').
   * @param {string} totalSourceSelector - Selector del elemento con el total a pagar (ej. '#show-total-producto').
   * @param {Object} [options]
   * @param {string} [options.modalSelector='#change-modal'] - Selector del <dialog> modal.
   */
  constructor(triggerSelector, totalSourceSelector, options = {}) {
    this.triggerSelector = triggerSelector;
    this.totalSourceSelector = totalSourceSelector;
    this.modalSelector = options.modalSelector ?? "#change-modal";

    this.controller = null;
    this.initialized = false;

    this.triggerEl = null;
    this.totalSourceEl = null;
    this.modal = null;
    this.closeBtn = null;
    this.totalInput = null;
    this.paidInput = null;
    this.quickAmountsEl = null;
    this.clearBtn = null;
    this.changeBox = null;
    this.changeAmountEl = null;
    this.breakdownList = null;

    this.handleOpen = this.handleOpen.bind(this);
    this.handleClose = this.handleClose.bind(this);
    this.handleBackdropClick = this.handleBackdropClick.bind(this);
    this.handleModalClosed = this.handleModalClosed.bind(this);
    this.handleQuickAmountClick = this.handleQuickAmountClick.bind(this);
    this.handlePaidInput = this.handlePaidInput.bind(this);
    this.handleClear = this.handleClear.bind(this);
    this.destroy = this.destroy.bind(this);
  }

  init() {
    if (this.initialized) return this;

    this.triggerEl = document.querySelector(this.triggerSelector);
    this.totalSourceEl = document.querySelector(this.totalSourceSelector);
    this.modal = document.querySelector(this.modalSelector);

    if (!this.triggerEl) {
      console.warn(`[ChangeCalculator] No se encontró el botón disparador: ${this.triggerSelector}`);
      return this;
    }

    if (!this.modal) {
      console.warn(`[ChangeCalculator] No se encontró el modal: ${this.modalSelector}`);
      return this;
    }

    this.closeBtn = this.modal.querySelector("#close-modal-btn");
    this.totalInput = this.modal.querySelector("#total");
    this.paidInput = this.modal.querySelector("#paid");
    this.quickAmountsEl = this.modal.querySelector("#quick-amounts");
    this.clearBtn = this.modal.querySelector("#btn-clear");
    this.changeBox = this.modal.querySelector("#change-box");
    this.changeAmountEl = this.modal.querySelector("#change-amount");
    this.breakdownList = this.modal.querySelector("#breakdown-list");

    if (this.totalInput) {
      this.totalInput.readOnly = true;
      this.totalInput.setAttribute("aria-readonly", "true");
    }

    this.controller = new AbortController();
    const { signal } = this.controller;

    this.buildQuickButtons();

    this.triggerEl.addEventListener("click", this.handleOpen, { signal });
    this.closeBtn?.addEventListener("click", this.handleClose, { signal });
    this.modal.addEventListener("click", this.handleBackdropClick, { signal });
    this.modal.addEventListener("close", this.handleModalClosed, { signal });
    this.quickAmountsEl?.addEventListener("click", this.handleQuickAmountClick, { signal });
    this.paidInput?.addEventListener("input", this.handlePaidInput, { signal });
    this.clearBtn?.addEventListener("click", this.handleClear, { signal });
    window.addEventListener("pagehide", this.destroy, { once: true, signal });

    this.syncTotalFromSource();
    this.calculate();
    this.initialized = true;

    return this;
  }

  static formatCOP(amount) {
    return COP_FORMATTER.format(Math.round(amount));
  }

  /**
   * Parsea textos como "$ 12.500", "12,500.00", "12500" o "0" a número entero en COP.
   */
  static parseAmount(rawValue) {
    if (typeof rawValue === "number") {
      return Number.isFinite(rawValue) ? Math.max(0, Math.round(rawValue)) : 0;
    }

    const cleaned = String(rawValue ?? "")
      .trim()
      .replace(/[^\d.,-]/g, "");

    if (!cleaned || cleaned === "-") return 0;

    // Si tiene punto como separador de miles en formato es-CO (ej. 15.000 o 1.250.000)
    const normalized = /^\d{1,3}(\.\d{3})+$/.test(cleaned)
      ? cleaned.replace(/\./g, "")
      : cleaned.replace(/,/g, "");

    const parsed = Number.parseFloat(normalized);
    return Number.isFinite(parsed) ? Math.max(0, Math.round(parsed)) : 0;
  }

  syncTotalFromSource() {
    if (!this.totalInput) return;
    const rawText = this.totalSourceEl ? this.totalSourceEl.textContent : "0";
    const totalValue = ChangeCalculator.parseAmount(rawText);
    this.totalInput.value = String(totalValue);
  }

  computeBreakdown(change) {
    let remaining = Math.round(change);
    const items = [];

    for (const denom of COP_CONFIG.denominations) {
      const count = Math.floor(remaining / denom);
      if (count > 0) {
        items.push({ denom, count });
        remaining -= count * denom;
      }
    }

    return { items, remainder: remaining };
  }

  setEmptyBreakdown(message) {
    if (!this.breakdownList) return;
    const li = document.createElement("li");
    li.className = "empty-msg";
    li.textContent = message;
    this.breakdownList.replaceChildren(li);
  }

  renderBreakdown(items, remainder) {
    if (!this.breakdownList) return;
    const fragment = document.createDocumentFragment();

    for (const { denom, count } of items) {
      const li = document.createElement("li");
      li.className = "denom-item";

      const denomSpan = document.createElement("span");
      denomSpan.textContent = ChangeCalculator.formatCOP(denom);

      const countStrong = document.createElement("strong");
      countStrong.textContent = `x${count}`;

      li.append(denomSpan, countStrong);
      fragment.appendChild(li);
    }

    if (remainder > 0) {
      const remLi = document.createElement("li");
      remLi.className = "empty-msg";
      remLi.textContent = `Residuo menor a $ 50: ${ChangeCalculator.formatCOP(remainder)}`;
      fragment.appendChild(remLi);
    }

    this.breakdownList.replaceChildren(fragment);
  }

  calculate() {
    if (!this.totalInput || !this.paidInput || !this.changeAmountEl || !this.changeBox) return;

    const total = ChangeCalculator.parseAmount(this.totalInput.value);
    const paid = Number(this.paidInput.value);

    this.changeBox.classList.remove("error");

    if (!Number.isFinite(paid) || paid < 0) {
      this.changeAmountEl.textContent = ChangeCalculator.formatCOP(0);
      this.setEmptyBreakdown("Ingresa un efectivo recibido válido mayor o igual a 0.");
      return;
    }

    if (paid < total) {
      this.changeBox.classList.add("error");
      this.changeAmountEl.textContent = `Faltan ${ChangeCalculator.formatCOP(total - paid)}`;
      this.setEmptyBreakdown("El efectivo recibido es menor al total a pagar.");
      return;
    }

    const change = Math.round(paid - total);
    this.changeAmountEl.textContent = ChangeCalculator.formatCOP(change);

    if (change === 0) {
      this.setEmptyBreakdown("Pago exacto, no hay devuelto.");
      return;
    }

    const { items, remainder } = this.computeBreakdown(change);
    this.renderBreakdown(items, remainder);
  }

  buildQuickButtons() {
    if (!this.quickAmountsEl) return;
    const fragment = document.createDocumentFragment();

    for (const amount of COP_CONFIG.quickAmounts) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.dataset.amount = String(amount);
      btn.textContent = `+ ${ChangeCalculator.formatCOP(amount)}`;
      fragment.appendChild(btn);
    }

    this.quickAmountsEl.replaceChildren(fragment);
  }

  resetPaidInput() {
    if (this.paidInput) {
      this.paidInput.value = "";
    }
    this.syncTotalFromSource();
    this.calculate();
  }

  handleOpen() {
    this.syncTotalFromSource();
    this.calculate();

    if (!this.modal.open) {
      this.modal.showModal();
      this.paidInput?.focus();
    }
  }

  handleClose() {
    if (this.modal?.open) {
      this.modal.close();
    }
  }

  handleBackdropClick(event) {
    if (event.target === this.modal) {
      this.handleClose();
    }
  }

  handleModalClosed() {
    this.resetPaidInput();
    this.triggerEl?.focus();
  }

  handleQuickAmountClick(event) {
    const chip = event.target.closest("button[data-amount]");
    if (!chip || !this.paidInput) return;

    const increment = Number(chip.dataset.amount) || 0;
    const current = Number(this.paidInput.value) || 0;
    this.paidInput.value = String(Math.round(current + increment));
    this.calculate();
  }

  handlePaidInput() {
    this.calculate();
  }

  handleClear() {
    if (this.paidInput) {
      this.paidInput.value = "";
    }
    this.syncTotalFromSource();
    this.calculate();
    this.paidInput?.focus();
  }

  destroy() {
    if (this.controller) {
      this.controller.abort();
      this.controller = null;
    }

    this.triggerEl = null;
    this.totalSourceEl = null;
    this.modal = null;
    this.closeBtn = null;
    this.totalInput = null;
    this.paidInput = null;
    this.quickAmountsEl = null;
    this.clearBtn = null;
    this.changeBox = null;
    this.changeAmountEl = null;
    this.breakdownList = null;
    this.initialized = false;
  }
}
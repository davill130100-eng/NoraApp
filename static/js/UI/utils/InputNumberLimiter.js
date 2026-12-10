/**
 * Clase para limitar la cantidad de dígitos
 * permitidos en un input.
 *
 * Uso:
 * const limiter = InputNumberLimiter.init(inputElement, 5);
 */
export class InputNumberLimiter {
  /**
   * @param {HTMLInputElement} input - Input objetivo.
   * @param {number} maxLength - Cantidad máxima de dígitos permitidos.
   */


  static init(selector, maxLength = 5) {
      const input = document.querySelector(selector);

      if (!input) return;

      new InputNumberLimiter(input, maxLength).init();
  }

  constructor(input, maxLength = 5) {

    this.input = input;

    if (!(this.input instanceof HTMLInputElement)) {
      throw new Error("El argumento 'input' debe ser un HTMLInputElement.");
    }

    if (typeof maxLength !== "number" || maxLength <= 0) {
      throw new Error("El argumento 'maxLength' debe ser un número mayor a 0.");
    }

    this.maxLength = maxLength;

    this.handleInput = this.handleInput.bind(this);
  }

  /**
   * Inicializa el limitador.
   */
  init() {
    this.input.addEventListener("input", this.handleInput);
  }

  /**
   * Destruye el listener del input.
   */
  destroy() {
    this.input.removeEventListener("input", this.handleInput);
  }

  /**
   * Maneja el evento input.
   * Limita la cantidad de caracteres.
   *
   * @private
   */
  handleInput() {
    // Elimina caracteres no numéricos
    this.input.value = this.input.value.replace(/[^0-9.,]/g, "");

    // Limita longitud
    if (this.input.value.length > this.maxLength) {
      this.input.value = this.input.value.slice(0, this.maxLength);
    }
  }
}
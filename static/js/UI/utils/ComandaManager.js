/**
 * Gestor de comanda con separación de responsabilidades, control de fugas de memoria
 * mediante AbortController y sincronización reactiva hacia formulario JSON (Django).
 */
export class GestorComanda {
  /**
   * @param {Object} config
   * @param {string|HTMLElement} config.tablaSelector - Selector o elemento <table>.
   * @param {string|HTMLElement} [config.cardSelector='.producto-card'] - Contenedor/card con data-producto-*.
   * @param {string|HTMLElement} config.btnAgregarSelector - Botón o selector de añadir producto.
   * @param {string|HTMLElement} config.btnRemoverSelector - Botón o selector de remover producto.
   * @param {string|HTMLElement} config.totalSelector - Elemento <span> donde se muestra el total.
   * @param {string|HTMLElement} config.formSelector - Elemento <form> de envío.
   * @param {string} [config.medioPagoSelector='input[name="medio_pago"]'] - Selector de radios de pago.
   * @param {string} [config.estadoCuentaSelector='.save-btn[data-estado-cuenta]'] - Botones de acción (cobrar/comandar).
   * @param {string} [config.campoDatosName='datos-pedido'] - Name/ID del campo oculto con el JSON.
   * @param {string|HTMLElement} [config.scopeSelector=document] - Contenedor raíz para delegación de eventos.
   * @param {Object} [config.formatoMoneda] - Opciones de Intl.NumberFormat.
   * @param {boolean} [config.validarEnBotonEstado=false] - Si es true, valida productos y medio de pago al clicar el botón de estado.
   */
  constructor(config = {}) {
    this.#validarConfiguracion(config);

    this.abortController = new AbortController();
    this.signal = this.abortController.signal;

    this.scope = this.#resolverElemento(config.scopeSelector ?? document, false);
    this.tabla = this.#resolverElemento(config.tablaSelector, true);
    this.tbody = this.tabla.querySelector('tbody') ?? this.#crearTbody();
    this.totalEl = this.#resolverElemento(config.totalSelector, true);
    this.form = this.#resolverElemento(config.formSelector, true);

    this.cardSelector = config.cardSelector ?? '.producto-card';
    this.btnAgregarSelector = config.btnAgregarSelector;
    this.btnRemoverSelector = config.btnRemoverSelector;
    this.medioPagoSelector = config.medioPagoSelector ?? 'input[name="medio_pago"]';
    this.estadoCuentaSelector = config.estadoCuentaSelector ?? '.save-btn[data-estado-cuenta]';
    this.campoDatosName = config.campoDatosName ?? 'datos-pedido';
    this.validarEnBotonEstado = Boolean(config.validarEnBotonEstado);

    /** @type {number|string|null} */
    this.estadoCuenta = null;

    this.formatter = new Intl.NumberFormat(config.locale ?? 'es-CO', {
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
      ...config.formatoMoneda,
    });

    /** @type {Map<string, { id: string, nombre: string, precio: number, cantidad: number }>} */
    this.items = new Map();

    this.campoDatos = this.#asegurarCampoDatos();
    this.#limpiarFilaVaciaInicial();
    this.#bindEventos();
    this.#sincronizarTodo();
  }

  // =========================================================================
  // 1. VALIDACIÓN Y RESOLUCIÓN DEL DOM
  // =========================================================================

  #validarConfiguracion(config) {
    const requeridos = ['tablaSelector', 'btnAgregarSelector', 'btnRemoverSelector', 'totalSelector', 'formSelector'];
    for (const key of requeridos) {
      if (!config[key]) {
        throw new Error(`[GestorComanda] Falta el selector requerido: "${key}".`);
      }
    }
  }

  #resolverElemento(target, obligatorio = true) {
    if (target instanceof HTMLElement || target === document) {
      return target;
    }
    if (typeof target === 'string' && target.trim() !== '') {
      const el = document.querySelector(target);
      if (!el && obligatorio) {
        throw new Error(`[GestorComanda] No se encontró el elemento para el selector: "${target}".`);
      }
      return el;
    }
    if (obligatorio) {
      throw new TypeError('[GestorComanda] Selector inválido.');
    }
    return null;
  }

  #crearTbody() {
    const tbody = document.createElement('tbody');
    this.tabla.appendChild(tbody);
    return tbody;
  }

  #limpiarFilaVaciaInicial() {
    for (const tr of Array.from(this.tbody.querySelectorAll('tr'))) {
      if (!tr.dataset.productoId && tr.children.length === 0) {
        tr.remove();
      } else if (!tr.dataset.productoId && tr.textContent.trim() === '') {
        tr.remove();
      }
    }
  }

  #asegurarCampoDatos() {
    let input =
      this.form.querySelector(`[name="${CSS.escape(this.campoDatosName)}"]`) ??
      this.form.querySelector(`#${CSS.escape(this.campoDatosName)}`);

    if (!input) {
      input = document.createElement('input');
      input.type = 'hidden';
      input.name = this.campoDatosName;
      input.id = this.campoDatosName;
      this.form.appendChild(input);
    } else if (!input.name) {
      input.name = this.campoDatosName;
    }
    return input;
  }

  // =========================================================================
  // 2. EXTRACCIÓN Y NORMALIZACIÓN DE DATOS DE PRODUCTO Y FORMULARIO
  // =========================================================================

  #extraerProductoDesdeCard(cardEl) {
    if (!(cardEl instanceof HTMLElement)) {
      throw new Error('[GestorComanda] No se pudo localizar el elemento contenedor del producto.');
    }

    const { dataset } = cardEl;
    const idRaw = dataset.productoId ?? dataset.id ?? dataset.productoGrupoId;
    const nombreRaw = dataset.productoNombre ?? dataset.nombre;
    const precioRaw = dataset.productoPrecio ?? dataset.precio;

    const id = String(idRaw ?? '').trim();
    const nombre = String(nombreRaw ?? '').trim();
    const precio = Number.parseFloat(String(precioRaw ?? '').replace(',', '.'));

    if (!id) {
      throw new Error('[GestorComanda] El producto no tiene "data-producto-id".');
    }
    if (!nombre) {
      throw new Error(`[GestorComanda] El producto "${id}" no tiene "data-producto-nombre".`);
    }
    if (!Number.isFinite(precio) || precio < 0) {
      throw new Error(`[GestorComanda] El producto "${nombre}" tiene un precio inválido: "${precioRaw}".`);
    }

    return { id, nombre, precio };
  }

  #localizarCardParaBoton(boton) {
    const cardCercana = boton.closest(this.cardSelector);
    if (cardCercana) return cardCercana;

    const cards = Array.from(this.scope.querySelectorAll(this.cardSelector));
    if (cards.length === 1) return cards[0];

    if (boton.dataset?.productoId || boton.dataset?.id || boton.dataset?.productoGrupoId) {
      return boton;
    }

    return null;
  }

  #normalizarValorPrimitivo(raw) {
    if (raw === undefined || raw === null) return null;
    const limpio = String(raw).trim();
    if (limpio === '') return null;
    const num = Number(limpio);
    return Number.isNaN(num) ? limpio : num;
  }

  #obtenerNumeroMesa() {
    return this.#normalizarValorPrimitivo(this.form.dataset.numeroMesa);
  }

  #obtenerMedioPagoSeleccionado() {
    const checked =
      this.scope.querySelector(`${this.medioPagoSelector}:checked`) ??
      document.querySelector(`${this.medioPagoSelector}:checked`);
    if (!checked) return null;
    return this.#normalizarValorPrimitivo(checked.value);
  }

  #perteneceAlFormulario(elemento) {
    if (this.scope.contains(elemento) || this.form.contains(elemento)) {
      return true;
    }
    const formAttr = elemento.getAttribute('form');
    return Boolean(formAttr && this.form.id && formAttr === this.form.id);
  }

  // =========================================================================
  // 3. LÓGICA DE NEGOCIO (AÑADIR / REMOVER / ELIMINAR / ESTADO)
  // =========================================================================

  agregarProducto(productoData) {
    const actual = this.items.get(productoData.id);
    if (actual) {
      actual.cantidad += 1;
      actual.nombre = productoData.nombre;
      actual.precio = productoData.precio;
    } else {
      this.items.set(productoData.id, {
        id: productoData.id,
        nombre: productoData.nombre,
        precio: productoData.precio,
        cantidad: 1,
      });
    }
    this.#sincronizarTodo();
  }

  removerUnidadProducto(productoId) {
    const id = String(productoId ?? '');
    const actual = this.items.get(id);
    if (!actual) return;

    if (actual.cantidad > 1) {
      actual.cantidad -= 1;
    } else {
      this.items.delete(id);
    }
    this.#sincronizarTodo();
  }

  eliminarProducto(productoId) {
    const id = String(productoId ?? '');
    if (!this.items.has(id)) return;

    this.items.delete(id);
    this.#sincronizarTodo();
  }

/**
   * Carga un listado inicial de productos (por ejemplo, al editar un pedido existente)
   * y sincroniza la tabla, el total y el campo oculto de datos.
   * @param {Array<{ id: string|number, nombre: string, precio: number|string, cantidad: number|string }>} items
   */
  cargarItemsIniciales(items = []) {
    this.items.clear();

    if (!Array.isArray(items)) {
      this.#sincronizarTodo();
      return;
    }

    for (const rawItem of items) {
      if (!rawItem || typeof rawItem !== 'object') continue;

      const id = String(rawItem.id ?? '').trim();
      const nombre = String(rawItem.nombre ?? '').trim();
      const precio = Number.parseFloat(String(rawItem.precio ?? '').replace(',', '.'));
      const cantidad = Number.parseInt(String(rawItem.cantidad ?? '0'), 10);

      if (!id || !nombre || !Number.isFinite(precio) || precio < 0 || !Number.isInteger(cantidad) || cantidad < 1) {
        continue;
      }

      const existente = this.items.get(id);
      if (existente) {
        existente.cantidad += cantidad;
        existente.nombre = nombre;
        existente.precio = precio;
      } else {
        this.items.set(id, { id, nombre, precio, cantidad });
      }
    }

    this.#sincronizarTodo();
  }

  establecerEstadoCuenta(estado) {
    this.estadoCuenta = this.#normalizarValorPrimitivo(estado);
    this.#actualizarCampoFormulario();
  }

  calcularTotal() {
    let total = 0;
    for (const item of this.items.values()) {
      total += item.precio * item.cantidad;
    }
    return Number(total.toFixed(2));
  }

  #obtenerNumeroPedido() {
    return this.#normalizarValorPrimitivo(this.form.dataset.numeroPedido);
  }

  #obtenerEsBarra() {
    const raw = String(this.form.dataset.esBarra ?? '').trim().toLowerCase();
    if (raw === 'true' || raw === '1') return true;
    if (raw === 'false' || raw === '0') return false;
    return null;
  }

  obtenerPayloadDjango() {
    const productos = [];
    for (const item of this.items.values()) {
      productos.push({
        id: Number.isNaN(Number(item.id)) ? item.id : Number(item.id),
        cantidad: item.cantidad,
      });
    }

    return {
      productos,
      total: this.calcularTotal(),
      medio_pago: this.#obtenerMedioPagoSeleccionado(),
      numero_mesa: this.#obtenerNumeroMesa(),
      numero_pedido: this.#obtenerNumeroPedido(),
      es_barra: this.#obtenerEsBarra(),
      estado_cuenta: this.estadoCuenta,
    };
  }

  // =========================================================================
  // 4. RENDERIZADO Y SINCRONIZACIÓN CON EL DOM / FORMULARIO
  // =========================================================================

  #sincronizarTodo() {
    this.#renderizarTabla();
    this.#renderizarTotal();
    this.#actualizarCampoFormulario();
  }

  #renderizarTabla() {
    const filasActuales = new Map();
    for (const tr of this.tbody.querySelectorAll('tr[data-producto-id]')) {
      filasActuales.set(tr.dataset.productoId, tr);
    }

    for (const [id, tr] of filasActuales.entries()) {
      if (!this.items.has(id)) {
        tr.remove();
        filasActuales.delete(id);
      }
    }

    for (const item of this.items.values()) {
      let tr = filasActuales.get(item.id);
      if (!tr) {
        tr = this.#crearFilaProducto(item);
        this.tbody.appendChild(tr);
      } else {
        this.#actualizarContenidoFila(tr, item);
      }
    }
  }

  #crearFilaProducto(item) {
    const tr = document.createElement('tr');
    tr.dataset.productoId = item.id;

    const tdNombre = document.createElement('td');
    tdNombre.className = 'producto-nombre text-start text-warning fw-bold border-start-0';
    tdNombre.dataset.nombreProducto = item.nombre;
    tdNombre.title = item.nombre;

    const divTruncate = document.createElement('div');
    divTruncate.className = 'text-truncate';
    divTruncate.textContent = item.nombre;
    tdNombre.appendChild(divTruncate);

    const tdCantidad = document.createElement('td');
    tdCantidad.className = 'producto-cantidad text-center';
    tdCantidad.textContent = String(item.cantidad);

    const tdPrecio = document.createElement('td');
    tdPrecio.className = 'producto-precio text-center text-greenlight fw-bold';
    tdPrecio.dataset.precioUnitario = String(item.precio);
    tdPrecio.textContent = this.formatter.format(item.precio);

    const tdAccion = document.createElement('td');
    tdAccion.className = 'fw-bold border-end-0 text-center';

    const btnGroup = document.createElement('div');
    btnGroup.className = 'btn-group';

    btnGroup.append(
      this.#crearBotonAccion(
        'btn btn-primary border border-primary shadow-inset-left-bottom btn-sm fila-add-btn hover-lift',
        'bi bi-plus-lg',
        'Añadir unidad'
      ),
      this.#crearBotonAccion(
        'btn btn-danger border-danger shadow-inset-left-bottom btn-sm fila-remove-btn hover-lift',
        'bi bi-dash-lg',
        'Quitar unidad'
      ),
      this.#crearBotonAccion(
        'btn btn-warning shadow-inset-left-bottom btn-sm fila-delete-btn hover-lift text-adjust',
        'bi bi-trash3-fill text-adjust',
        'Eliminar producto'
      )
    );

    tdAccion.appendChild(btnGroup);
    tr.append(tdNombre, tdCantidad, tdPrecio, tdAccion);
    return tr;
  }

  #crearBotonAccion(className, iconClass, ariaLabel) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = className;
    btn.setAttribute('aria-label', ariaLabel);

    const icon = document.createElement('i');
    icon.className = iconClass;
    btn.appendChild(icon);
    return btn;
  }

  #actualizarContenidoFila(tr, item) {
    const tdNombre = tr.querySelector('.producto-nombre');
    if (tdNombre) {
      tdNombre.dataset.nombreProducto = item.nombre;
      tdNombre.title = item.nombre;
      const divTruncate = tdNombre.querySelector('.text-truncate');
      if (divTruncate) divTruncate.textContent = item.nombre;
    }

    const tdCantidad = tr.querySelector('.producto-cantidad');
    if (tdCantidad) {
      tdCantidad.textContent = String(item.cantidad);
    }

    const tdPrecio = tr.querySelector('.producto-precio');
    if (tdPrecio) {
      tdPrecio.dataset.precioUnitario = String(item.precio);
      tdPrecio.textContent = this.formatter.format(item.precio);
    }
  }

  #renderizarTotal() {
    this.totalEl.textContent = this.formatter.format(this.calcularTotal());
  }

  #actualizarCampoFormulario() {
    const payload = this.obtenerPayloadDjango();
    this.campoDatos.value = JSON.stringify(payload);
    this.campoDatos.dispatchEvent(new Event('change', { bubbles: true }));
  }

  // =========================================================================
  // 5. MANEJO DE EVENTOS Y LIMPIEZA DE MEMORIA
  // =========================================================================

  #bindEventos() {
    // Escuchamos en document para capturar botones con form="form-productos" aunque estén fuera de scope
    document.addEventListener('click', this.#handleClick, { signal: this.signal });

    // Cambios en radios de medio de pago
    this.scope.addEventListener('change', this.#handleChange, { signal: this.signal });
  }

  #handleClick = (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;

    try {
      // A) Botones de estado de cuenta (Cobrar / Comandar) -> solo actualiza estado y payload
      const btnEstado = target.closest(this.estadoCuentaSelector);
      if (btnEstado && this.#perteneceAlFormulario(btnEstado)) {
        this.estadoCuenta = this.#normalizarValorPrimitivo(btnEstado.dataset.estadoCuenta);
        this.#actualizarCampoFormulario();

        if (this.validarEnBotonEstado) {
          this.#validarEstadoParaEnvio();
        }
        return;
      }

      // B) Botones auxiliares dentro de una fila de la tabla
      const fila = target.closest('tr[data-producto-id]');
      if (fila && this.tbody.contains(fila)) {
        const productoId = fila.dataset.productoId;

        if (target.closest('.fila-add-btn')) {
          const item = this.items.get(productoId);
          if (item) this.agregarProducto(item);
          return;
        }
        if (target.closest('.fila-remove-btn')) {
          this.removerUnidadProducto(productoId);
          return;
        }
        if (target.closest('.fila-delete-btn')) {
          this.eliminarProducto(productoId);
          return;
        }
      }

      // C) Botón general de añadir producto
      const btnAdd = target.closest(this.btnAgregarSelector);
      if (btnAdd && this.scope.contains(btnAdd)) {
        const card = this.#localizarCardParaBoton(btnAdd);
        const productoData = this.#extraerProductoDesdeCard(card);
        this.agregarProducto(productoData);
        return;
      }

      // D) Botón general de remover producto
      const btnRemove = target.closest(this.btnRemoverSelector);
      if (btnRemove && this.scope.contains(btnRemove)) {
        const card = this.#localizarCardParaBoton(btnRemove);
        const productoData = this.#extraerProductoDesdeCard(card);
        this.removerUnidadProducto(productoData.id);
      }
    } catch (error) {
      this.#reportarError(error);
    }
  };

  #handleChange = (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;

    if (target.matches(this.medioPagoSelector)) {
      this.#actualizarCampoFormulario();
    }
  };

  #validarEstadoParaEnvio() {
    if (this.items.size === 0) {
      throw new Error('Debe agregar al menos un producto a la comanda.');
    }
    if (this.#obtenerMedioPagoSeleccionado() === null) {
      throw new Error('Debe seleccionar un medio de pago.');
    }
  }

  #reportarError(error) {
    console.error('[GestorComanda]', error);
    this.form.dispatchEvent(
      new CustomEvent('comanda:error', {
        detail: { message: error.message, error },
        bubbles: true,
      })
    );
  }

  /**
   * Libera todos los event listeners y limpia referencias para evitar fugas de memoria.
   */
  destroy() {
    this.abortController.abort();
    this.items.clear();
  }
}
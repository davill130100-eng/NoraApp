// ===============================
// CONFIG. COMPOSICION PRODUCTO
// ===============================
export class ProductManager {

    constructor(
        btn_add_product,
        btn_remove_product,
        table_products,
        input_CP,
        input_PRV,
        input_PV,
        input_CM,
        input_MU
    ) {

        if (
            !btn_add_product ||
            !btn_remove_product ||
            !table_products ||
            !input_CP ||
            !input_PRV ||
            !input_PV ||
            !input_CM ||
            !input_MU
        ) {
            console.error(
                "Argumentos incompletos, deben agregarse 2 botones, 1 tabla y 5 inputs"
            );
            return;
        }

        this.btn_add_product = document.querySelectorAll(btn_add_product);
        this.btn_remove_product = document.querySelectorAll(btn_remove_product);
        this.table_products = document.querySelector(table_products);

        this.input_CP = document.querySelector(input_CP);
        this.input_PRV = document.querySelector(input_PRV);
        this.input_PV = document.querySelector(input_PV);
        this.input_CM = document.querySelector(input_CM);
        this.input_MU = document.querySelector(input_MU);

        if (
            this.btn_add_product.length === 0 ||
            this.btn_remove_product.length === 0 ||
            !this.table_products ||
            !this.input_CP ||
            !this.input_PRV ||
            !this.input_PV ||
            !this.input_CM ||
            !this.input_MU
        ) {
            console.error(
                "Los botones, tabla o campos no existen en el DOM"
            );
            return;
        }

        this.init();
    }

    init() {
        this._add_product();
        this._remove_product();
        this._bind_quantity_events();
        this._calculate_totals();
        this._set_insumos_asociados(
            this._get_insumos_asociados()
        );
        this._estimate_MU();
    }

    // ===============================
    // AGREGAR PRODUCTO
    // ===============================
    _add_product() {

        this.btn_add_product.forEach((add_btn) => {

            add_btn.addEventListener("click", (event) => {

                const button = event.currentTarget;

                const id_insumo = button.dataset.identificador;
                const name_prod = button.dataset.nombre;
                const unid_med_prod = button.dataset.unidad_medida;
                const precio_comp_prod = button.dataset.precio_compra;
                const precio_vent_prod = button.dataset.precio_venta;

                if (
                    !id_insumo ||
                    !name_prod ||
                    !unid_med_prod ||
                    precio_comp_prod === undefined ||
                    precio_vent_prod === undefined
                ) {
                    console.error(
                        "Los datos del producto están incompletos"
                    );
                    return;
                }

                // Evitar productos duplicados
                const existing_row = this.table_products.querySelector(
                    `tbody tr[id="${CSS.escape(id_insumo)}"]`
                );

                if (existing_row) {
                    return;
                }

                this._insert_table_row(
                    this.table_products,
                    id_insumo,
                    name_prod,
                    unid_med_prod,
                    precio_comp_prod,
                    precio_vent_prod
                );

                // Actualizar insumos asociados
                this._set_insumos_asociados(
                    this._get_insumos_asociados()
                );

            });

        });
    }

    // ===============================
    // REMOVER PRODUCTO
    // ===============================
    _remove_product() {

        this.btn_remove_product.forEach((remove_btn) => {

            remove_btn.addEventListener("click", (event) => {

                const button = event.currentTarget;

                const id_prod = button.dataset.identificador;

                const row = this.table_products.querySelector(
                    `tbody tr[id="${CSS.escape(id_prod)}"]`
                );

                if (!row) {
                    return;
                }

                // Eliminar fila
                row.remove();

                // Actualizar insumos asociados
                this._set_insumos_asociados(
                    this._get_insumos_asociados()
                );

                // Recalcular todos los valores
                this._calculate_totals();

            });

        });

    }

    // ===============================
    // INSERTAR FILA
    // ===============================
    _insert_table_row(
        tabla_prod,
        id_insumo,
        nombre_insumo,
        unid_med_insumo,
        precio_compra,
        precio_venta
    ) {

        const tbody_table_prod = tabla_prod.querySelector("tbody");

        if (!tbody_table_prod) {
            console.error("La tabla no contiene un <tbody>");
            return false;
        }

        const precioCompra = parseFloat(precio_compra) || 0;
        const precioVenta = parseFloat(precio_venta) || 0;

        const new_row = document.createElement("tr");

        new_row.id = `${id_insumo}`;

        new_row.dataset.precioCompra = precioCompra;
        new_row.dataset.precioVenta = precioVenta;

        new_row.innerHTML = `
            <td>
                ${nombre_insumo}
            </td>

            <td class="text-start">

                <div 
                    class="input-group m-0 p-0 rounded border"
                    style="width:100px; height:35px;"
                >

                    <input
                        type="text"
                        step="any"
                        min="0"
                        class="form-control input-sm border-0 p-0 ps-2 h-100 producto-cantidad"
                        id="producto_${id_insumo}"
                        value="0"
                    >

                    <span class="input-group-text bg-black h-100 border-0">
                        <p 
                            class="m-0 text-orange"
                            style="font-size:13px;"
                        >
                            ${unid_med_insumo}
                        </p>
                    </span>

                </div>

            </td>

            <td class="text-start text-primary fw-bold">
                $${precioCompra.toFixed(1)} * ${unid_med_insumo}
            </td>

            <td class="text-success fw-bold">
                $${precioVenta.toFixed(1)} * ${unid_med_insumo}
            </td>
        `;

        new_row.classList.add("fila-animada");

        tbody_table_prod.appendChild(new_row);

        this._bind_quantity_events();

        return true;
    }

    // ===============================
    // ASOCIAR INSUMOS
    // ===============================
    _get_insumos_asociados() {

        const insumos = [];

        const rows = this.table_products.querySelectorAll(
            "tbody tr"
        );

        rows.forEach((row) => {

            const id_insumo = row.id;

            const inputCantidad = row.querySelector(
                ".producto-cantidad"
            );

            if (!id_insumo || !inputCantidad) {
                return;
            }

            const cantidad = parseFloat(
                inputCantidad.value
            );

            if (
                Number.isNaN(cantidad) ||
                cantidad <= 0
            ) {
                return;
            }

            insumos.push({
                id_insumo: Number(id_insumo),
                cantidad: cantidad
            });

        });

        return insumos;
    }


    _set_insumos_asociados(insumos) {

        const input = document.querySelector("#insumos_asociados");

        if (!input) {
            console.error("No existe #insumos_asociados");
            return;
        }

        input.value = JSON.stringify(insumos);
    }

    // ===============================
    // CALCULAR TOTALES
    // ===============================
    _calculate_totals() {

        let costoProduccion = 0;
        let precioRelativoVenta = 0;


        const rows = this.table_products.querySelectorAll(
            "tbody tr"
        );


        rows.forEach((row) => {

            const inputCantidad = row.querySelector(
                ".producto-cantidad"
            );

            if (!inputCantidad) {
                return;
            }

            const cantidad = parseFloat(inputCantidad.value) || 0;

            const precioCompra =
                parseFloat(row.dataset.precioCompra) || 0;

            const precioVenta =
                parseFloat(row.dataset.precioVenta) || 0;

            costoProduccion += cantidad * precioCompra;


            precioRelativoVenta += cantidad * precioVenta;

        });


        // ===============================
        // ASIGNAR RESULTADOS
        // ===============================
        this.input_CP.value = costoProduccion.toFixed(1);

        this.input_CP.dispatchEvent(new Event('change', {
            bubbles: true
        }));

        this.input_CP.dispatchEvent(new Event('blur', {
            bubbles: true
        }));

        this.input_PRV.value = precioRelativoVenta.toFixed(1);

    }

    // ===============================
    // ESTIMAR UTILIDAD
    // ===============================
    _estimate_MU() {
        const calcularMU = () => {
            const pv = parseFloat(this.input_PV.value) || 0;
            const cp = parseFloat(this.input_CP.value) || 0;
            const cm = parseFloat(this.input_CM.value) || 0;

            // Si PV y CM no tienen valor, no se realiza el cálculo
            if (this.input_PV.value.trim() === '' || this.input_CM.value.trim() === '') {
                this.input_MU.value = '';
                return;
            }

            // MU = PV - CP - CM
            const resultado = pv - cp - cm;

            this.input_MU.value = resultado.toFixed(1);

        };

        this.input_PV.addEventListener('blur', calcularMU);

        this.input_CM.addEventListener('blur', calcularMU);

        this.input_CP.addEventListener('blur', calcularMU);
    }

    // ===============================
    // EVENTOS DE CANTIDAD
    // ===============================
    _bind_quantity_events() {

        const inputs = this.table_products.querySelectorAll(
            ".producto-cantidad"
        );

        inputs.forEach((input) => {

            // Evitar registrar el mismo evento dos veces
            if (input.dataset.listenerAttached === "true") {
                return;
            }

            input.dataset.listenerAttached = "true";

            input.addEventListener("input", () => {

                this._calculate_totals();

                this._set_insumos_asociados(
                    this._get_insumos_asociados()
                );

            });

        });
    }


}

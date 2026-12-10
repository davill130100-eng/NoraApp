export class ModalInventario {

            /*
            Dispara un formulario modal para la entrada y salida de cantidades en un inventario
            */

            constructor(selectorBoton) {
                this.botones = document.querySelectorAll(selectorBoton);

                if (this.botones.length === 0) {
                    return;
                }

                this.inicializar();
            }

            inicializar() {
                this.botones.forEach((boton) => {
                    boton.addEventListener('click', () => {
                        const idRegistro = boton.dataset.id;
                        const nameRegistro = boton.dataset.name;
                        const token = boton.dataset.token;

                        this.abrirModal(idRegistro, nameRegistro, token);
                    });
                });
            }

            abrirModal(idRegistro, nameRegistro, token) {
                Swal.fire({
                    title: `INSUMO: ${nameRegistro}`,
                    html: `
                        <form id="formMovimiento" action="{% url 'registrar_movimiento' %}" method="POST" class="d-flex flex-column gap-2">

                            <input type="hidden" name="csrfmiddlewaretoken" value="${token}">

                            <input value="${idRegistro}" name="insumo" class="d-none">

                            <fieldset class="filter rounded p-2 d-flex flex-row gap-2 text-dark">

                                <h5 class="fw-bold text-start text-dark m-0">
                                    Tipo de movimiento:
                                </h5>

                                <label class="badge bg-success-subtle border border-success">

                                    <input
                                        type="radio"
                                        name="tipo"
                                        value="entrada"
                                        checked
                                        required
                                    >
                                    Entrada

                                </label>

                                <label class="badge bg-danger-subtle border border-danger">

                                    <input
                                        type="radio"
                                        name="tipo"
                                        value="salida"
                                        required
                                    >
                                    Salida

                                </label>

                            </fieldset>

                            <fieldset class="filter rounded p-2">

                                <div class="input-group active-border-group">

                                    <span class="input-group-text px-1 bg-black border border-dark text-orange">
                                        CANTIDAD:
                                    </span>

                                    <input
                                        type="text"
                                        id="valor"
                                        name="cantidad"
                                        class="form-control border-0 input-focus"
                                        placeholder="Ingrese el valor"
                                        maxlength="100"
                                        required
                                        autocomplete="off"
                                    >
                                </div> 

                            </fieldset>

                            <fieldset class="filter rounded p-2">

                                <div class="input-group active-border-group">

                                    <span class="input-group-text px-1 bg-black border border-dark text-orange">
                                        OBSERVACION:
                                    </span>

                                    <input
                                        type="text"
                                        id="observacion"
                                        name="observacion"
                                        class="form-control border-0"
                                        placeholder="Ingrese una observación"
                                        maxlength="100"
                                        style="resize: none;"
                                    >
                                
                                </div>

                            </fieldset>
                        </form>
                    `,
                    background: '#010101',
                    color: '#daa404',
                    customClass: {
                        popup: 'custom-swal-inventario'
                    },
                    showCancelButton: true,
                    confirmButtonText:
                        '<i class="bi bi-check-circle"></i> Confirmar',
                    cancelButtonText:
                        '<i class="bi bi-x-circle"></i> Cancelar',
                    focusConfirm: false,

                    didOpen: () => {
                        const valor = document.getElementById('valor');

                        valor.addEventListener('input', (event) => {
                            event.target.value = event.target.value.replace(
                                /[^\p{L}\p{N}.,\s]/gu,
                                ''
                            );
                        });
                    },

                    preConfirm: () => {
                        const form = document.getElementById('formMovimiento');

                        const tipo = form.querySelector(
                            'input[name="tipo"]:checked'
                        );

                        const cantidad = document.getElementById('valor').value.trim();

                        const observacion = document
                            .getElementById('observacion')
                            .value
                            .trim();

                        if (!tipo) {
                            Swal.showValidationMessage(
                                'Debe seleccionar Entrada o Salida'
                            );
                            return false;
                        }

                        if (!cantidad) {
                            Swal.showValidationMessage(
                                'El campo cantidad es obligatorio'
                            );
                            return false;
                        }

                        // Validar cantidad numérica
                        const cantidadNormalizada = cantidad.replace(',', '.');

                        if (isNaN(cantidadNormalizada) || Number(cantidadNormalizada) <= 0) {
                            Swal.showValidationMessage(
                                'La cantidad debe ser un número mayor a 0'
                            );
                            return false;
                        }

                        return true;
                    }
                }).then((resultado) => {
                    if (resultado.isConfirmed) {
                        const form = document.getElementById('formMovimiento');

                        form.submit();
                    }
                });
            }
        }
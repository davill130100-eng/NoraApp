export class ArqueoDataTable {

    /**
 * Inicializa el DataTable exclusivo para Arqueos.
 *
 * @param {string} selector  - Selector CSS de la tabla.
 */

    static init(selector) {
      const selector_table = document.querySelector(selector);

        if (!selector_table) return;

        new ArqueoDataTable(selector_table);
    }

    constructor(selector) {

        if (!selector) {
            throw new Error('Debe proporcionar un selector válido.');
        }

        this.selector = selector;

        if (!this.selector) {
            throw new Error(`No se encontró la tabla: ${selector}`);
        }

        this.initialize();
        
    }

    /**
     * Inicializa DataTable con configuración personalizada.
     *
     * @private
     */
    initialize() {

        const dataInfo = this.selector.dataset.info || '';

        $(this.selector).DataTable({

            responsive: true,

            paging: false,

            searching: false,

            ordering: false,

            info: true,

            select: true,

            language: {

                select: {
                    rows: {
                        1: '1 fila seleccionada'
                    }
                },

                processing: 'Procesando...',

                search: 'Buscar:',

                info: `${dataInfo}`
            }
        });
    }
}
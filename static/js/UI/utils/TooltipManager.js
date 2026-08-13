  /* =============================
    ACTIVADOR TOOLTIPS
    ==============================*/
    export class TooltipManager {
        /**
         - Añade tooltips informativos de la libreria Bootstrap a cada elemento configurado con `configs.selector`, si `configs.enableFlag` es valido.
        * @param {Object} configs - Configuraciones
        * @param {boolean} configs.enableFlag - Flag inicializador
        * @param {string} configs.selector - Selector afectar
         */

        static init(configs){
            const { enableFlag, selector } = configs;

            const matches = document.querySelectorAll(selector);

            if (matches.length === 0) return;

            new TooltipManager(configs);
        }

        constructor(configs) {

            const { enableFlag, selector } = configs;

            if (typeof enableFlag !== 'boolean') {
                throw new Error('TooltipManager requiere un flag booleano');
            }

            if (typeof selector !== 'string' || selector.trim() === '') {
                throw new Error('TooltipManager requiere un selector válido');
            }

            this.selector = selector;
            this.tooltips = [];

            const matches = document.querySelectorAll(this.selector);

            if (matches.length === 0) {
                this.tooltips = [];
                return;
            }

            if (enableFlag) {
                this.start();
            }
        }

        /* ==========================================
        Inicializar tooltips en elementos configurados
        =============================================*/
        start() {
            const triggers = Array.from(document.querySelectorAll(this.selector));
            this.tooltips = triggers.map(el => new bootstrap.Tooltip(el));
            return this.tooltips;
        }
    }
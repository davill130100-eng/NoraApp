/**
 * Filtra elementos según el valor seleccionado en un <select>.
 */
export class SelectFilter {

    /**
     * @param {string} selectSelector Selector del <select>.
     * @param {string} itemSelector Selector de los elementos a filtrar.
     * @param {string} dataAttribute Nombre del atributo data usado para comparar.
     */
    constructor(selectSelector, itemSelector, dataAttribute = 'tipoInsumo') {
        this.select = document.querySelector(selectSelector);
        this.itemSelector = itemSelector;
        this.dataAttribute = dataAttribute;

        if (!this.select) {
            return;
        }

        this.select.addEventListener('change', () => this.filter());

        this.filter();
    }

    /**
     * Aplica el filtro.
     */
    filter() {
        const items = document.querySelectorAll(this.itemSelector);

        if (!items.length) {
            return;
        }

        const selectedValue = this.select.value;

        items.forEach(item => {
            const itemValue = item.dataset[this.dataAttribute];

            item.style.display =
                !selectedValue || itemValue === selectedValue
                    ? ''
                    : 'none';
        });
    }
}

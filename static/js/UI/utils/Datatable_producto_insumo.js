// ===============================
// TABLA INSUMOS 
// ===============================
export class DatatableInsumosProducto{
    constructor(table_selector){
        if(!table_selector){
            console.warn("Se requiere la tabla para continuar.")
        }

        this.init(table_selector);
    }

    init(table_selector){
        this._instanceTable(table_selector);
    }

    _instanceTable(table_selector){
        $(table_selector).DataTable({
            responsive: true,
            paging: false,  
            autoWidth: false,
            scrollCollapse: true,      
            searching: false,     
            ordering: false,      
            info: false,           
            scrollY: "510px",
            language: {
                zeroRecords: " ",
                emptyTable: "No se encontraron insumos para seleccionar",
            },
        });
    }
}

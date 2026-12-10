import { DatatableInsumosProducto } from "../UI/utils/Datatable_producto_insumo.js";
import { ProductManager } from "../UI/utils/ProductManager.js";
import { ImageUploadManager } from '../UI/utils/ImageUploaderManager.js';


//=========================
// APLICACION
//=========================
try {

    new DatatableInsumosProducto('#tabla-insumos')

    new ProductManager(
        ".btn_add_product",
        ".btn_remove_product",
        "#tabla-productos",
        "#costo_produccion",
        "#precio_r_venta",
        "#precio_venta",
        "#costo_mantenimiento",
        "#margen_utilidad"
    ); 

     new ImageUploadManager(
        '#imagen_producto',
        '#preview-imagen'
    )

} catch (error) {
    console.error(error);
}
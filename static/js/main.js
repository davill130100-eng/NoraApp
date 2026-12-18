import { TooltipManager } from './UI/utils/TooltipManager.js';
import { LottieIconManager } from './UI/utils/LottieIconManager.js';
import { BackButtonManager } from './UI/utils/BackWindowButton.js';
import { NumberFormatter } from './UI/utils/NumberFormatter.js';
import { ActiveBordersGroupForm } from './UI/utils/ActiveBordersGroupForm.js';
import { DataTableES } from './UI/utils/DatatableGeneral.js';
import { ArqueoDataTable } from './UI/utils/DatatableArqueos.js';
import { ConfirmationManager } from './UI/utils/ModalConfirmAction.js';
import { ToastMessagesSweet2 } from './UI/utils/ToastMessagesSweet2.js';
import { ElementFocus } from "./UI/utils/InputFocus.js";
import { InputNumberLimiter } from "./UI/utils/InputNumberLimiter.js";
import { MouseOverSimulator } from "./UI/utils/MouseOverSimulator.js";
import { ProductFilter } from "./UI/utils/ProductFilter.js";
import { SelectFilter } from "./UI/utils/SelectFilter.js";



// ===============================
//  CONSTANTES 
// ===============================
const ON = true;

const ACTIVE_BORDER_ELEMENTS = document.querySelectorAll('.active-border-group');
const MESSAGES = document.getElementById('data-messages')?.dataset.messages;


// ===============================
// APLICACION
// ===============================
try{

    // ===============================
    // Inicializar tooltips Bootstrap
    // ===============================
    TooltipManager.init({
        enableFlag: ON, 
        selector: '[data-bs-toggle="tooltip"]'
    });

    // ===============================
    // Inicializar iconos Lottie
    // ===============================
    new LottieIconManager({
        enableFlag: ON, 
        selector: [
            { id: "principal-icon" },
            { id: "home-icon" },
            { id: "user-icon" },
            { id: "ventas-icon" },
            { id: "productos-icon" },
            { id: "bases-icon" },
            { id: "grupos-icon" },
            { id: "arqueos-icon" },
            { id: "cierres-icon" },
            { id: "retiros-icon" },
            { id: "mesas-icon" },
            { id: "inventarios-icon" },
            { id: "config-icon" }
        ]
    });

    // ===============================
    // Habilitar botón de retroceso
    // ===============================
    new BackButtonManager({
        enableFlag: ON,
        selector: '#backButton'
    });

    // ===============================
    // Habilitar Formateador numerico
    // ===============================
    new NumberFormatter('.format-numbers');

    // ===============================
    // Habilitar elemento enfocado
    // ===============================
    new ActiveBordersGroupForm(ACTIVE_BORDER_ELEMENTS);

    // ===============================
    // Habilitar DataTable general
    // ===============================
    new DataTableES('#mi-tabla');

    // ===============================
    // Habilitar DataTable arqueo/cierres
    // ===============================
    ArqueoDataTable.init('#tabla-arqueo');

    // ===============================
    // Inicializar Modal confirmacion
    // ===============================

    /* LOGOUT */
    new ConfirmationManager(
        '#logout-btn',
        {
            dataAttr: 'msj_logout',
            onConfirmAction: 'submit',
            enableEnterKey: ON,
        }
    )
    /* CREAR/EDITAR */
    new ConfirmationManager(
        ".save-btn", {
            dataAttr: "msj_create",
            onConfirmAction: "submit",
            enableEnterKey: ON,
            extraSelector: ".valor"
        });

    /* ELIMINAR */
    new ConfirmationManager(
        ".delete-btn", {
            dataAttr: "msj_delete",
            enableEnterKey: ON,
            onConfirmAction: "redirect"
        }
    );

    // ===============================
    //  Inicializar Toasts Sweet2
    // ===============================
    new ToastMessagesSweet2(MESSAGES, ON);

    // ===============================
    //  Aplicar enfoque a campo
    // ===============================
    ElementFocus.init('.input-focus');

    // ===============================
    //  Limitar campo numerico
    // ===============================
    InputNumberLimiter.init("#monto", 10);
    InputNumberLimiter.init(".limit-number", 3);
    InputNumberLimiter.init(".limit-ten-num", 10);

    // ===============================
    //  Anunciar tooltip informativo
    // ===============================
    //MouseOverSimulator.init("#show_tip", 1000);

    // ===============================
    //  Activar filtro de insumos
    // ===============================
    new ProductFilter(
        '#q_nombre_insumo',
        '.insumo_tr'
    ).init();

    // ===============================
    //  Activar filtro tipo de insumos
    // ===============================
    new SelectFilter(
        '#tipo_insumo',
        '.insumo_tr',
        'tipoInsumo'
    );

}catch(err){
    console.error(err);
}


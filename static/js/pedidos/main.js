import { SmoothWheelScroll } from "../UI/utils/SmoothWheelScroll.js";
import { ProductFilter } from "../UI/utils/ProductFilter.js";
import { RadioPanelController } from '../UI/utils/RadioPanelController.js';
import { GestorComanda } from "../UI/utils/ComandaManager.js";
import { ChangeCalculator } from "../UI/utils/ChangeCalculator.js";
import { AutoFocusEmptyField } from "../UI/utils/AutofocusEmptyField.js";
import { CalculatorModalToggle } from "../UI/utils/CalculatorModalToggle.js";

//=========================
// CONSTS
//=========================
const SEARCH_PRODUCT_FIELD_SELECTOR = "#productos-filter";
const CARD_PRODUCT_EL_SELECTOR = ".producto-card";
const CONFIG_TOGGLE_GROUPS_PRODUCTS = {
  radioSelector: '.toggle-panel-products',
  panelSelector: CARD_PRODUCT_EL_SELECTOR,
  relationAttribute: 'data-producto-grupo-id',
  useHidden: true,
};

function leerItemsIniciales() {
  const scriptEl = document.getElementById("pedido-inicial-data");
  if (!scriptEl) return [];

  try {
    const parsed = JSON.parse(scriptEl.textContent || "[]");
    return Array.isArray(parsed) ? parsed : [];
  } catch (error) {
    console.error("[editar_main] Error al parsear #pedido-inicial-data:", error);
    return [];
  }
}

//=========================
// APLICACION
//=========================
try {
    // Enfocar campo al iniciar ventana
    new AutoFocusEmptyField({formSelector: '#searchFormProductos'}).init();

    // Aplicar efecto de scroll suave
    new SmoothWheelScroll('#panelGrupos', {
        speed: 1.5,
        easing: 0.08
    }).init();

    new SmoothWheelScroll('#panelProductos', {
        speed: 1.5,
        easing: 0.08
    }).init();

    new SmoothWheelScroll('#tablaContainer', {
        speed: 2.5,
        easing: 0.08
    }).init();

    // Buscador de productos
    new ProductFilter(
        SEARCH_PRODUCT_FIELD_SELECTOR,
        CARD_PRODUCT_EL_SELECTOR
    ).init();

    // Filtrador de productos pro gurpo
    new RadioPanelController(CONFIG_TOGGLE_GROUPS_PRODUCTS).init();
    
    // Maquetacion visual y textual de comanda de producto
    const gestorComanda = new GestorComanda({
        tablaSelector: '#tabla-comanda',
        cardSelector: CARD_PRODUCT_EL_SELECTOR,
        btnAgregarSelector: '.producto-add-btn',
        btnRemoverSelector: '.producto-remove-btn',
        totalSelector: '#show-total-producto',
        formSelector: '#form-productos',
        medioPagoSelector: 'input[name="medio_pago"]',
        campoDatosName: 'datos-pedido',
    });

    gestorComanda.cargarItemsIniciales(leerItemsIniciales());

    // Escuchar errores de validación y mostrar alertas en UI
    document.getElementById('form-productos')?.addEventListener('comanda:error', (e) => {
        alert(e.detail.message);
    });

    // Calcular devueltos de cuenta en efectivo
    new ChangeCalculator("#calc-dialog", "#show-total-producto").init();

    new CalculatorModalToggle('#open-calculator');
} catch (error) {
    console.error(error);
}

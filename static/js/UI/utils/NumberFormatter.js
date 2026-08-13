export class NumberFormatter {

    static init(selector) {

        if (typeof selector !== "string") {
            console.warn("El selector debe ser un string válido.");
            return null;
        }

        const elements = document.querySelectorAll(selector);

        if (!elements.length) {
            return null;
        }

        return new NumberFormatter(selector);
    }

    constructor(selector) {

        const elements = document.querySelectorAll(selector);

        elements.forEach(element => {

            const rawValue = (
                element.tagName === "INPUT"
                    ? element.value
                    : element.innerText
            );

            if (!rawValue || typeof rawValue !== "string") {
                return;
            }

            const cleanedValue = rawValue.replace(/\D/g, "");

            if (!cleanedValue.length) {
                return;
            }

            const number = Number(cleanedValue);

            if (Number.isNaN(number)) {
                return;
            }

            const formatted = new Intl.NumberFormat("es-ES")
                .format(number);

            if (element.tagName === "INPUT") {
                element.value = formatted;
            } else {
                element.innerText = formatted;
            }

        });
    }
}
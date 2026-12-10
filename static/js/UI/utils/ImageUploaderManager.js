// ===============================
// CONFIG. SUBIDA DE IMAGEN
// ===============================
export class ImageUploadManager {

    /**
     * @param {string} input_image Selector CSS del input type="file".
     * @param {string} img_el Selector CSS del elemento <img> para el preview.
     */
    constructor(input_image, img_el) {

        // Validación de parámetros
        if (!input_image || !img_el) {
            console.warn(
                "Se requiere el campo y el elemento de la imagen."
            );
            return;
        }

        // Obtener elementos del DOM
        this.input_image = document.querySelector(input_image);
        this.img_el = document.querySelector(img_el);

        // Validación de existencia en el DOM
        if (!this.input_image || !this.img_el) {
            console.warn(
                "Se requiere que el campo y el elemento de la imagen existan en el DOM."
            );
            return;
        }

        // Configuración del recorte
        this.WIDTH = 800;
        this.HEIGHT = 800;

        // Inicializar
        this.init();
    }


    /**
     * Inicializa los eventos y funcionalidades del administrador.
     *
     * @returns {void}
     */
    init() {
        this._preview_image();
        this._recut_image();
    }

    /**
     * Agrega el evento para previsualizar la imagen seleccionada.
     *
     * La imagen seleccionada se muestra inmediatamente en el elemento
     * <img> mediante URL.createObjectURL().
     *
     * @returns {void}
     */
    _preview_image() {

        this.input_image.addEventListener("change", (event) => {

            const file = event.target.files[0];

            if (!file) {
                return;
            }

            // Validar que sea una imagen
            if (!file.type.startsWith("image/")) {
                alert("Selecciona un archivo de imagen válido.");
                event.target.value = "";
                return;
            }

            // Mostrar preview
            this.img_el.src = URL.createObjectURL(file);
        });
    }


    /**
     * Procesa la imagen seleccionada para convertirla en una imagen
     * cuadrada de las dimensiones configuradas.
     *
     * El recorte mantiene la proporción original de la imagen y elimina
     * el excedente de los lados o de la parte superior/inferior.
     *
     * Ejemplo:
     *
     * Imagen original:
     * 1920 x 1080
     *
     * Resultado:
     * 100 x 100
     *
     * @returns {void}
     */
    _recut_image() {

        this.input_image.addEventListener("change", (event) => {

            const file = event.target.files[0];

            if (!file) {
                return;
            }

            // Validar que sea una imagen
            if (!file.type.startsWith("image/")) {
                alert("Selecciona una imagen válida.");
                event.target.value = "";
                return;
            }

            // Crear objeto Image para procesar el archivo
            const img = new Image();

            img.onload = () => {

                // Crear canvas con las dimensiones finales
                const canvas = document.createElement("canvas");
                const ctx = canvas.getContext("2d");

                canvas.width = this.WIDTH;
                canvas.height = this.HEIGHT;

                /*
                * Calculamos la escala necesaria para cubrir
                * completamente el canvas manteniendo la proporción.
                *
                * Math.max() garantiza que tanto el ancho como
                * el alto cubran completamente el área de destino.
                */
                const scale = Math.max(
                    this.WIDTH / img.width,
                    this.HEIGHT / img.height
                );

                // Nuevas dimensiones manteniendo proporción
                const newWidth = img.width * scale;
                const newHeight = img.height * scale;

                /*
                * Centramos la imagen dentro del canvas.
                *
                * El excedente queda fuera del canvas y, por tanto,
                * funciona como un recorte centrado.
                */
                const x = (this.WIDTH - newWidth) / 2;
                const y = (this.HEIGHT - newHeight) / 2;

                // Dibujar imagen recortada y redimensionada
                ctx.drawImage(
                    img,
                    x,
                    y,
                    newWidth,
                    newHeight
                );

                // Mostrar resultado en el preview
                this.img_el.src = canvas.toDataURL(
                    "image/jpeg",
                    0.9
                );

                this.img_el.style.display = "block";

                /*
                * Convertimos el canvas en Blob para posteriormente
                * crear un nuevo File.
                */
                canvas.toBlob(
                    (blob) => {

                        if (!blob) {
                            console.warn(
                                "No fue posible procesar la imagen."
                            );
                            return;
                        }

                        // Crear nuevo archivo
                        const newFile = new File(
                            [blob],
                            "imagen.jpg",
                            {
                                type: "image/jpeg",
                                lastModified: Date.now()
                            }
                        );

                        /*
                        * DataTransfer permite crear una nueva
                        * FileList y reemplazar el archivo original
                        * seleccionado en el input.
                        */
                        const dataTransfer = new DataTransfer();

                        dataTransfer.items.add(newFile);

                        this.input_image.files =
                            dataTransfer.files;

                    },
                    "image/jpeg",
                    0.9
                );
            };

            // Cargar la imagen original
            img.src = URL.createObjectURL(file);
        });
    }
}

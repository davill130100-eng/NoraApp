# myProject

This is a Django project named **myProject** with an app called **Nora**.

## Setup Instructions

1. **Clone the repository:**
   ```
   git clone <repository-url>
   cd myProject
   ```

2. **Create a virtual environment:**
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

4. **Run migrations:**
   ```
   python manage.py migrate
   ```

5. **Start the development server:**
   ```
   python manage.py runserver
   ```

## Usage

- Access the application at `http://127.0.0.1:8000/`.
- Admin interface can be accessed at `http://127.0.0.1:8000/admin/`.

## Contributing

Feel free to submit issues or pull requests for improvements or bug fixes.


----------------------------------------------------------------------------------------------------
PROMPTS
----------------------------------------------------------------------------------------------------

## CONSTRUIR COMANDA DE PRODUCTOS:

retorna una clase js que se encargue de; añadir y remover productos en una tabla segun los botones sleeccionados, calcular valores y asignar valores en campos visuales, construir un formulario en formato json (diccionario) para enviarlos a un servidor(django/python):

1. la clase recibe los siguientes selectores:

-una tabla donde agregara/removera filas(productos):

<table class="table table-sm border border-secondary table-hover table-bordered w-100 mb-0"
id="tabla-comanda" >

   <thead class="table-secondary border-0">
      <tr>
         <th class="text-adjust">PRODUCTO</th>
         <th class="text-truncate text-adjust">CANTIDAD</th>
         <th class="text-truncate text-adjust">PRECIO * C/U.</th>
         <th class="text-adjust">ACCION</th>
      </tr>
   </thead>

   <tbody>
      <tr>
            
      </tr>
   </tbody>

</table>

-un div de donde obtendra los datasets de la informacion de un producto:

<div class="producto-card card border-warning border-opacity-50 p-0"
id="product-card"
data-producto-grupo-id="{{ producto.grupo_id }}"
data-producto-nombre="{{ producto.nombre_producto }}"
data-producto-precio="{{ producto.precio_venta }}">

-un boton de añadir producto:

 <button class="producto-add-btn btn btn-primary p-1 shadow-inset-left-bottom rounded-start-0"
type="button" 
id="btn-agregar-producto">
   <i class="bi bi-plus-lg"></i>
</button>

-un botron de remover un producto:

<button class="producto-remove-btn btn btn-danger p-1 shadow-inset-left-bottom rounded-start-0"
type="button" 
id="btn-remover-producto">
   <i class="bi bi-dash-lg"></i>
</button>

-un span 'total' donde mostrara la totalizacion de los precios de productos en la tabla:

<span class="input-group-text border-start-0 m-0 w-55 ps-0 text start bg-success-subtle border-success" 
id="show-total-producto">0</span>

-un formulario que se encargara de enviar el post al servidor (datos para registrar la comanda)
<form class="input-group w-100"
id="form-productos">

-4 checks de medio de pago (que habilitaran el boton de 'Finalizar cuenta' solo si se selecciona alguno):
<span class="input-group-text p-0 w-25">
   <input class="btn-check hover-lift shadow-inset-left-bottom w-100"
   name="medio_pago"
   id="check-efectivo"
   value="1"
   autocomplete="off"
   checked="true"
   type="radio">
   <label class="btn btn-outline-success border-light border-opacity-75 w-100 px-1 text-adjust text-light shadow-inset-left-bottom fw-bold hover-lift text-truncate rounded-start rounded-end-0"
   for="check-efectivo"
   >
   EFECTIVO
   </label>
</span>

<span class="input-group-text p-0  w-25">
   <input class="btn-check hover-lift shadow-inset-left-bottom w-100"
   name="medio_pago"
   id="check-nequi"
   value="2"
   autocomplete="off"
   type="radio">

   <label class="btn btn-outline-pink border-light text-light w-100 px-1 text-adjust shadow-inset-left-bottom fw-bold hover-lift text-truncate rounded-0"
   for="check-nequi"
   >
   NEQUI
   </label>
</span>

<span class="input-group-text p-0  w-25">
   <input class="btn-check hover-lift shadow-inset-left-bottom w-100"
   name="medio_pago"
   id="check-daviplata"
   value="2"
   autocomplete="off"
   type="radio">

   <label class="btn btn-outline-danger border-light text-light w-100 px-1 text-adjust shadow-inset-left-bottom fw-bold hover-lift text-truncate rounded-0"
   for="check-daviplata"
   >
   DAVIPLATA
   </label>
</span>

<span class="input-group-text p-0  w-25">
   <input class="btn-check hover-lift shadow-inset-left-bottom w-100"
   name="medio_pago"
   id="check-tarjeta"
   value="2"
   autocomplete="off"
   type="radio">

   <label class="btn btn-outline-primary border-light text-light w-100 px-1 text-adjust shadow-inset-left-bottom fw-bold hover-lift text-truncate rounded-start-0 rounded-end"
   for="check-tarjeta"
   >
   TARJETA
   </label>
</span>

2. la clase escucha los botones de añadir y remover:

Añadir:
-Agrega una fila si no existe antes un producto ya añadido
-Aumenta el valor de la celda 'cantidad' si la cantidad es mayor a 1
-Suma el valor de la celda 'precio*c/u' y muestra el valor actualizado en el campo total
-Actualiza la cantidad en el campo de datos del formulario

Remover:
-Remueve una fila si el producto a remover solo tiene como cantidad = 1
-Disminuye el valor de la celda 'cantidad' si la cantidad es mayor a 1, si la cantidad es = 1 debe remover la fila
-Resta el valor de la celda 'precio*c/u' y muestra el valor actualizado en el campo total
-Actualiza la cantidad en el campo de datos del formulario

3. cada fila de producto tiene esta estructura:
 <tr>
   <td class="producto-nombre text-start text-warning fw-bold"
   data-nombre-producto="pechuga gratinada"
   title="data-producto-nombre">
      <div class="text-truncate">
         data-producto-nombre
      </div>
   </td>
   <td class="producto-nombre text-start">
      
   </td>
   <td class="producto-precio text-start text-greenlight fw-bold">
      data-producto-precio
   </td>
   <td class="fw-bold">
      <div class="btn-group">
         <button type="button" class="btn btn-primary border border-primary shadow-inset-left-bottom btn-sm producto-add-btn hover-lift">
               <i class="bi bi-plus-lg"></i>
         </button>
         <button type="button" class="btn btn-danger border-danger shadow-inset-left-bottom btn-sm producto-remove-btn hover-lift">
               <i class="bi bi-dash-lg"></i>
         </button>
         <button type="button" class="btn btn-warning shadow-inset-left-bottom btn-sm producto-delete-btn hover-lift">
               <i class="bi bi-trash3-fill text-adjust"></i>
         </button>
      </div>
   </td>
</tr>

los 3 botones auxiliares son para:
-añadir: añade 1  cantidad
-remover: remueve 1 cantidad
-borrar: limpia ese producto y sus datos (borrar en si la fila del producto) 

estos botones asumen la misma responsabilidad de los botones iniciales y afectan al campo del formulario 'datos-producto' y al campo de total

4. la clase actualiza el valor del campo 'datos-producto' del formulario en formato json, envia los id de los productos selccionados y las cantidades por cada uno.

Importante: contempla fugas de memoria, codigo moderno, apunta a separacio nde responsabilidades, manejo de errores, debes retornar la calse para ser inicializada pasandole los argumentos





## AGREGAR PEDIDO Y ACTUALIZAR MESA

Readapta esta vista de django a una que gestione la radicacion de un pedido (actualizar el estado de la mesa, asociar, pedido a mesa, registrar los productos aosciados, calcular el valor total y guardar o finalizar le pedido segun el estado recibido...) contempla validaciones, modernidad y crea utilidades (si son necesarias) para organizar la separacio nde responsabilidades

vista:

@login_required
@base_today_required
def agregar_pedido(request, numero_mesa=None):
    try:
        if request.method == 'POST':

            # ===================
            # VALIDACIONES
            # ===================
            raw_json = request.POST.get("datos-pedido", "").strip()
            if not raw_json:
                messages.error(request, "No se recibieron los datos de la comanda.")
                return redirect(request.path)

            try:
                datos_pedido = json.loads(raw_json)
            except json.JSONDecodeError:
                messages.error(request, "El formato de los datos del pedido no es válido.")
                return redirect(request.path)

            num_mesa_o_barra = datos_pedido.get("numero_mesa")
            es_barra = datos_pedido.get("es_barra")
            custom_msg_type = 'La Mesa: ' if es_barra else 'La Barra: '
            mesa = get_original_mesa_id.action.validate(
                model=Mesa,
                mesa_id=num_mesa_o_barra,
                es_barra=es_barra,
                fallback_numero_mesa=numero_mesa,
                strict=True,
            )

            if mesa.estado_mesa != 0:
                messages.error(request, f'{custom_msg_type}{num_mesa_o_barra}, ya cuenta con un pedido en curso')
                return redirect('barra')
            
            # ===================
            # EXTRACCION DATOS
            # ===================
            estado = datos_pedido.get("estado_cuenta")
            nuevos_productos = datos_pedido.get("productos") or []
            medio_pago_id = datos_pedido.get("medio_pago")

            # ===================
            # NORMALIZACION
            # ===================
            ultimo_pedido = Pedido.objects.order_by('numero_pedido').last()
            siguiente_numero_pedido = ultimo_pedido.numero_pedido + 1 if ultimo_pedido else 1
            
            messages.success(request, f'Mesa: {num_mesa_o_barra}, id: {mesa}')
            return redirect(request.path)

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
        
    #Cargar datos para la plantilla
    grupos = Grupo.objects.all().order_by('nombre_grupo')
    productos = Producto.objects.all().order_by('nombre_producto')
    ultimo_pedido = Pedido.objects.order_by('numero_pedido').last()
    siguiente_numero_pedido = ultimo_pedido.numero_pedido + 1 if ultimo_pedido else 1

    return render(request, 'pedidos/agregar_pedido.html', {
        'grupos': grupos,
        'productos': productos,
        'mesa_seleccionada': numero_mesa,
        'es_barra': numero_mesa in [100, 101, 102, 103, 104, 105],
        'numero_barra': numero_mesa - 99 if numero_mesa in [100, 101, 102, 103, 104, 105] else None,
        'siguiente_numero_pedido': siguiente_numero_pedido
    })

asi recibe el post desde el frontend:
{"productos":[],"total":0,"medio_pago":1,"numero_mesa":1,"es_barra":false,"estado_cuenta":null}

modelos a afectar:
class Mesa(models.Model):
    ESTADO_LIBRE = 0
    ESTADO_OCUPADA = 1

    ESTADOS_CHOICES = [
        (ESTADO_LIBRE, "Libre"),
        (ESTADO_OCUPADA, "Ocupada"),
    ]

    numero_mesa = models.IntegerField(unique=True)
    estado_mesa = models.IntegerField(
        choices=ESTADOS_CHOICES,
        default=ESTADO_LIBRE,
        null=True,
        blank=True,
    )
    pedido_asociado = models.IntegerField(null=True, blank=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True, null=True, blank=True)

    def __str__(self):
        return f"Mesa {self.numero_mesa} (Estado: {self.estado_mesa}, Pedido: {self.pedido_asociado})"

si se recibe un estado en 1 debe establecerse en ocupada si es 0 la mesa estara disponible



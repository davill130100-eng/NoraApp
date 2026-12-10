from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal

# ** ======================
# ** BASES
# ** ======================
class Base(models.Model):
    base_dia = models.IntegerField()
    base_observacion = models.CharField(max_length=100, null=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.base_dia, self.base_observacion, self.usuario.username

# ** ======================
# ** RETIROS DE CAJA
# ** ======================
class Retiro(models.Model):
    retiro_monto = models.IntegerField()
    retiro_observacion = models.CharField(max_length=100, null=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.retiro_monto, self.retiro_observacion, self.usuario.username

# ** ======================
# ** GRUPOS
# ** ======================
class Grupo(models.Model):
    nombre_grupo = models.CharField(max_length=100, unique=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.nombre_grupo

# ** ======================
# ** PRODUCTOS
# ** ======================
class Producto(models.Model):
    nombre_producto = models.CharField(max_length=100)
    grupo = models.ForeignKey(Grupo, on_delete=models.SET_NULL, null=True, related_name='productos')
    descripcion = models.TextField(blank=True, null=True)
    costo_adquisicion = models.DecimalField(max_digits=10, decimal_places=2)
    precio_relativo_venta = models.DecimalField(max_digits=10, decimal_places=2)
    precio_venta = models.DecimalField(max_digits=10, decimal_places=2)
    costo_mantenimiento = models.DecimalField(max_digits=10, decimal_places=2)
    margen_utilidad = models.DecimalField(max_digits=10, decimal_places=2)
    imagen_producto = models.ImageField(
        upload_to="productos/",
        default="productos/logo.png"
    )
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.nombre_producto

# ** ======================
# ** MESAS
# ** ======================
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

# ** ======================
# ** PEDIDOS
# ** ======================
class Pedido(models.Model):
    numero_pedido = models.AutoField(primary_key=True)
    mesa = models.ForeignKey('Mesa', on_delete=models.CASCADE, related_name='pedidos')
    productos = models.ManyToManyField('Producto', through='PedidoProducto', related_name='pedidos')
    total_pedido = models.IntegerField()
    estado_pedido = models.IntegerField(default=0)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Pedido #{self.numero_pedido}"

class PedidoProducto(models.Model):
    pedido = models.ForeignKey('Pedido', on_delete=models.CASCADE)
    producto = models.ForeignKey('Producto', on_delete=models.CASCADE)
    cantidad = models.PositiveIntegerField()

    class Meta:
        unique_together = ('pedido', 'producto')

    def __str__(self):
        return f"{self.pedido.numero_pedido} - {self.producto} x{self.cantidad}"

# ** ======================
# ** INVENTARIOS
# ** ======================
class UnidadMedida(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    abreviatura = models.CharField(max_length=10, unique=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Unidad de medida"
        verbose_name_plural = "Unidades de medida"

    def __str__(self):
        return f"{self.nombre} ({self.abreviatura})"
class TipoInsumo(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.nombre
class Insumo(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    unidad_medida = models.ForeignKey(
        UnidadMedida,
        on_delete=models.PROTECT,
        related_name="insumos"
    )
    tipo = models.ForeignKey(
        TipoInsumo,
        on_delete=models.PROTECT
    )
    stock = models.DecimalField(
        max_digits=12,
        decimal_places=1,
        default=Decimal("0.0")
    )
    stock_min = models.DecimalField(
        max_digits=12,
        decimal_places=1,
        default=Decimal("0.0")
    )
    precio_compra = models.DecimalField(
        max_digits=12,
        decimal_places=1,
        default=Decimal("0.0")
    )
    precio_venta = models.DecimalField(
        max_digits=12,
        decimal_places=1,
        default=Decimal("0.0")
    )
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.nombre
class MovimientoInsumo(models.Model):
    ENTRADA = "entrada"
    SALIDA = "salida"
    TIPOS = (
        (ENTRADA, "Entrada"),
        (SALIDA, "Salida"),
    )
    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.CASCADE,
        related_name="movimientos"
    )
    tipo = models.CharField(
        max_length=10,
        choices=TIPOS
    )
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=1
    )
    observacion = models.TextField(blank=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
class ProductoInsumo(models.Model):

    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE
    )

    insumo = models.ForeignKey(
        Insumo,
        on_delete=models.PROTECT
    )

    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=1
    )
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['producto', 'insumo'],
                name='unique_producto_insumo'
            )
        ]

# ** ======================
# ** CIERRES DE CAJA
# ** ======================
class Cierre(models.Model):
    base_cierre = models.IntegerField()
    retiros_cierre = models.IntegerField()
    vEfectivo_cierre = models.IntegerField()
    vNequi_cierre = models.IntegerField()
    vDavip_cierre = models.IntegerField()
    vTotal_cierre = models.IntegerField()
    tCaja_cierre = models.IntegerField()
    us_caja = models.IntegerField()
    obs_cierre = models.CharField(max_length=100, null=True)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.base_cierre, self.retiros_cierre, self.vEfectivo_cierre, self.vNequi_cierre, self.vDavip_cierre, self.vTotal_cierre, self.tCaja_cierre, self.us_caja, self.obs_cierre   

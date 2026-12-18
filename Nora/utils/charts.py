from datetime import datetime, time, timedelta
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from django.db.models import Prefetch

def calculate_daily_total(modelo, campo_fecha, campo_valor):
    """
    - Suma los valores de un campo numérico en un modelo durante el día actual
    según la zona horaria activa de Django, retorna el total.
    """
    tz = timezone.get_current_timezone()
    hoy_local = timezone.localtime(timezone.now(), tz).date()

    inicio_dia = timezone.make_aware(datetime.combine(hoy_local, time.min), tz)
    siguiente_dia = timezone.make_aware(
        datetime.combine(hoy_local + timedelta(days=1), time.min),
        tz,
    )

    resultado = modelo.objects.filter(
        **{
            f"{campo_fecha}__gte": inicio_dia,
            f"{campo_fecha}__lt": siguiente_dia,
        }
    ).aggregate(total=Sum(campo_valor))

    return resultado["total"] or 0

def calculate_daily_typesales_percentages(modelo, campo_fecha, campo_valor, campo_estado, estados):
    """
    - Calcula el porcentaje de ventas por estado (medio de pago) sobre el total del día actual
    según la zona horaria activa de Django.
    """
    tz = timezone.get_current_timezone()
    hoy_local = timezone.localtime(timezone.now(), tz).date()

    inicio_dia = timezone.make_aware(datetime.combine(hoy_local, time.min), tz)
    siguiente_dia = timezone.make_aware(
        datetime.combine(hoy_local + timedelta(days=1), time.min),
        tz,
    )

    filtro_hoy = {
        f"{campo_fecha}__gte": inicio_dia,
        f"{campo_fecha}__lt": siguiente_dia,
    }

    total_general = (
        modelo.objects.filter(**filtro_hoy)
        .aggregate(total=Sum(campo_valor))["total"]
        or 0
    )

    resultados = {}

    if total_general == 0:
        for estado in estados:
            resultados[estado] = 0
        return resultados

    for estado in estados:
        total_estado = (
            modelo.objects.filter(**filtro_hoy, **{campo_estado: estado})
            .aggregate(total=Sum(campo_valor))["total"]
            or 0
        )
        porcentaje = (total_estado / total_general) * 100
        resultados[estado] = round(porcentaje, 2)

    return resultados

def calculate_daily_totals_by_typesales(
    modelo, campo_fecha, campo_valor, campo_estado, estados):
    """
    Retorna los totales acumulados por estado (medio de pago) del día actual
    según la zona horaria activa de Django.
    """
    tz = timezone.get_current_timezone()
    hoy_local = timezone.localtime(timezone.now(), tz).date()

    inicio_dia = timezone.make_aware(datetime.combine(hoy_local, time.min), tz)
    siguiente_dia = timezone.make_aware(
        datetime.combine(hoy_local + timedelta(days=1), time.min),
        tz,
    )

    resultados = {}

    for estado in estados:
        total_estado = (
            modelo.objects.filter(
                **{
                    f"{campo_fecha}__gte": inicio_dia,
                    f"{campo_fecha}__lt": siguiente_dia,
                    campo_estado: estado,
                }
            )
            .aggregate(total=Sum(campo_valor))["total"]
            or 0
        )

        resultados[estado] = total_estado

    return resultados

def get_top_selling_products_today(
    pedido_producto_model,
    limit=3,
    campo_fecha="pedido__creado_en",
    campo_producto="producto",
    campo_cantidad="cantidad",
    estados_excluidos=None,
    campo_estado="pedido__estado_pedido",
):
    """
    Obtiene los N productos más vendidos (por defecto el top 3) durante el día
    local actual según la zona horaria activa de Django.

    Args:
        pedido_producto_model: Modelo intermedio (ej. PedidoProducto).
        limit (int): Cantidad máxima de productos a retornar. Por defecto 3.
        campo_fecha (str): Lookup de fecha/datetime hacia el pedido.
        campo_producto (str): Nombre del FK a Producto.
        campo_cantidad (str): Nombre del campo numérico de unidades vendidas.
        estados_excluidos (list | tuple | set | None): Estados a excluir.
        campo_estado (str): Lookup del estado en el pedido.

    Returns:
        list[dict]: Lista ordenada de diccionarios con `producto_id`,
        `nombre_producto` y `total_vendido` (vacía si no hay ventas hoy).
    """
    tz = timezone.get_current_timezone()
    hoy_local = timezone.localtime(timezone.now(), tz).date()

    inicio_dia = timezone.make_aware(datetime.combine(hoy_local, time.min), tz)
    siguiente_dia = timezone.make_aware(
        datetime.combine(hoy_local + timedelta(days=1), time.min),
        tz,
    )

    filtros = {
        f"{campo_fecha}__gte": inicio_dia,
        f"{campo_fecha}__lt": siguiente_dia,
        f"{campo_cantidad}__gt": 0,
    }

    queryset = pedido_producto_model.objects.filter(**filtros)

    if estados_excluidos:
        queryset = queryset.exclude(**{f"{campo_estado}__in": estados_excluidos})

    top_qs = (
        queryset.values(
            campo_producto,
            f"{campo_producto}__nombre_producto",
            f"{campo_producto}__imagen_producto",
        )
        .annotate(total_vendido=Sum(campo_cantidad))
        .order_by("-total_vendido")[:limit]
    )

    return [
    {
        "producto_id": item[campo_producto],
        "nombre_producto": item[f"{campo_producto}__nombre_producto"],
        "imagen_producto": item.get(f"{campo_producto}__imagen_producto"),
        "total_vendido": item["total_vendido"] or 0,
    }
    for item in top_qs
]

def _calculate_stock_products(
    producto_model,
    producto_insumo_model,
    campo_stock_insumo="stock",
    campo_cantidad_receta="cantidad",
    solo_activos=None,
):
    """
    Calcula cuántas unidades se pueden producir de cada producto según el
    stock disponible de sus insumos en `ProductoInsumo`.

    Retorna una lista de diccionarios ordenados de menor a mayor disponibilidad.
    """
    qs_productos = producto_model.objects.prefetch_related(
        Prefetch(
            "productoinsumo_set",
            queryset=producto_insumo_model.objects.select_related("insumo"),
        )
    )

    if solo_activos is not None:
        qs_productos = qs_productos.filter(**solo_activos)

    reporte = []

    for producto in qs_productos:
        recetas = list(producto.productoinsumo_set.all())
        if not recetas:
            continue

        unidades_por_insumo = []
        insumo_limitante = None
        menor_unidades = None

        for item in recetas:
            cantidad_req = item.cantidad
            if cantidad_req is None or cantidad_req <= 0:
                continue

            stock_actual = getattr(item.insumo, campo_stock_insumo, Decimal("0"))
            if stock_actual is None:
                stock_actual = Decimal("0")

            unidades_posibles = int(stock_actual // cantidad_req)
            unidades_por_insumo.append(unidades_posibles)

            if menor_unidades is None or unidades_posibles < menor_unidades:
                menor_unidades = unidades_posibles
                insumo_limitante = item.insumo

        if menor_unidades is None:
            continue

        imagen = (
            producto.imagen_producto.name
            if getattr(producto.imagen_producto, "name", None)
            else None
        )

        reporte.append(
            {
                "producto_id": producto.pk,
                "nombre_producto": producto.nombre_producto,
                "imagen_producto": imagen,
                "unidades_disponibles": menor_unidades,
                "insumo_limitante": str(insumo_limitante) if insumo_limitante else None,
                "stock_insumo_limitante": (
                    getattr(insumo_limitante, campo_stock_insumo, None)
                    if insumo_limitante
                    else None
                ),
            }
        )

    reporte.sort(key=lambda x: x["unidades_disponibles"])
    return reporte

def get_products_running_low(
    producto_model,
    producto_insumo_model,
    umbral_unidades=3,
    limit=3,
    campo_stock_insumo="stock",
):
    """
    Retorna los N productos más próximos a agotarse (con unidades disponibles
    entre 1 y `umbral_unidades`, inclusive), ordenados de menor a mayor stock.
    """
    candidatos = [
        item
        for item in _calculate_stock_products(
            producto_model=producto_model,
            producto_insumo_model=producto_insumo_model,
            campo_stock_insumo=campo_stock_insumo,
        )
        if 0 < item["unidades_disponibles"] <= umbral_unidades
    ]
    return candidatos[:limit]


def get_sold_out_products(
    producto_model,
    producto_insumo_model,
    limit=3,
    campo_stock_insumo="stock",
):
    """
    Retorna los N productos agotados (`unidades_disponibles <= 0`).
    """
    agotados = [
        item
        for item in _calculate_stock_products(
            producto_model=producto_model,
            producto_insumo_model=producto_insumo_model,
            campo_stock_insumo=campo_stock_insumo,
        )
        if item["unidades_disponibles"] <= 0
    ]
    return agotados[:limit]



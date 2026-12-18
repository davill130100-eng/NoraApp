from datetime import datetime
from typing import Any, Iterable, Tuple

from django.utils import timezone

from .formatter import format_cop
from .types import TicketData, TicketLine


def _to_local_datetime(dt: datetime | None) -> datetime:
    """Normaliza cualquier datetime a la zona horaria local activa de Django."""
    if dt is None:
        return timezone.localtime(timezone.now())
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, timezone.get_current_timezone())
    return timezone.localtime(dt)


def _resolver_mesa_label(mesa: Any) -> str:
    numero_mesa = getattr(mesa, "numero_mesa", None)
    identificador = numero_mesa if numero_mesa is not None else getattr(mesa, "pk", None)
    if identificador is None:
        return ""
    if identificador in range(100, 106):
        return f"LLEVAR {identificador - 99}"
    return f"MESA {identificador}"


def _resolver_responsable(usuario: Any) -> str:
    if usuario is None:
        return ""
    if getattr(usuario, "is_authenticated", False):
        return usuario.get_username()
    return str(usuario)


def pedido_to_ticket(
    pedido: Any,
    productos_a_crear: Iterable[Tuple[Any, int]],
    mesa: Any,
    responsible: str = "",
    is_comanda: bool = True,
    created_at: datetime | None = None,
) -> TicketData:
    """Convierte un pedido y sus productos nuevos en un TicketData para ESC/POS."""
    show_amounts = not is_comanda

    lines: list[TicketLine] = []
    for producto, cantidad in productos_a_crear:
        qty = int(cantidad)
        nombre = getattr(producto, "nombre_producto", str(producto))

        if show_amounts:
            precio_unitario = int(getattr(producto, "precio_venta", 0) or 0)
            amount: int | None = precio_unitario * qty
        else:
            amount = None

        lines.append(
            TicketLine(
                label=nombre,
                amount=amount,
                qty=qty,
            )
        )

    numero_pedido = getattr(pedido, "numero_pedido", getattr(pedido, "pk", ""))
    total_pedido = int(getattr(pedido, "total_pedido", 0) or 0) if show_amounts else None
    title = "COMANDA" if is_comanda else "CUENTA / FACTURA"
    kind = "comanda" if is_comanda else "cuenta"
    mesa_label = _resolver_mesa_label(mesa)
    timestamp = _to_local_datetime(created_at)

    return TicketData(
        title=title,
        reference=str(numero_pedido),
        responsible=responsible,
        lines=lines,
        total=total_pedido,
        footer_note=mesa_label,
        created_at=timestamp,
        open_drawer=not is_comanda,
        show_amounts=show_amounts,
        kind=kind,
    )


def retiro_to_ticket(
    retiro: Any,
    usuario: Any = None,
    open_drawer: bool = True,
    title: str = "RETIRO DE CAJA",
) -> TicketData:
    """Convierte una instancia de Retiro en un TicketData con monto entero sin decimales."""
    monto = int(getattr(retiro, "retiro_monto", 0) or 0)
    observacion = getattr(retiro, "retiro_observacion", None) or "Sin observación"
    responsable_obj = usuario if usuario is not None else getattr(retiro, "usuario", None)
    responsible = _resolver_responsable(responsable_obj)

    fecha_ref = (
        getattr(retiro, "actualizado_en", None)
        or getattr(retiro, "creado_en", None)
    )
    timestamp = _to_local_datetime(fecha_ref)

    return TicketData(
        title=title,
        reference=str(getattr(retiro, "pk", "")),
        responsible=responsible,
        lines=[TicketLine(label=observacion, amount=monto, qty=1)],
        total=None,
        footer_note="",
        created_at=timestamp,
        open_drawer=open_drawer,
        show_amounts=True,
        show_total=False,
        signature_line="firma:  _______________________",
        kind="retiro",
    )


def cierre_to_ticket(
    cierre: Any,
    usuario: Any = None,
    open_drawer: bool = True,
    title: str = "CIERRE DE CAJA",
) -> TicketData:
    """Convierte una instancia de Cierre en un TicketData con desglose y firma."""
    base = int(getattr(cierre, "base_cierre", 0) or 0)
    retiros = int(getattr(cierre, "retiros_cierre", 0) or 0)
    efectivo = int(getattr(cierre, "vEfectivo_cierre", 0) or 0)
    nequi = int(getattr(cierre, "vNequi_cierre", 0) or 0)
    daviplata = int(getattr(cierre, "vDavip_cierre", 0) or 0)
    tarjeta = int(getattr(cierre, "vTarjeta_cierre", 0) or 0)
    total_ventas = int(getattr(cierre, "vTotal_cierre", 0) or 0)
    caja_esperada = int(getattr(cierre, "tCaja_cierre", 0) or 0)
    caja_declarada = int(getattr(cierre, "us_caja", 0) or 0)
    diferencia = caja_declarada - caja_esperada

    responsable_obj = usuario if usuario is not None else getattr(cierre, "usuario", None)
    responsible = _resolver_responsable(responsable_obj)

    fecha_ref = (
        getattr(cierre, "actualizado_en", None)
        or getattr(cierre, "creado_en", None)
    )
    timestamp = _to_local_datetime(fecha_ref)

    lines = [
        TicketLine(label="Base inicial", amount=base, qty=1),
        TicketLine(label="Efectivo", amount=efectivo, qty=1),
        TicketLine(label="Nequi", amount=nequi, qty=1),
        TicketLine(label="Daviplata", amount=daviplata, qty=1),
        TicketLine(label="Tarjeta", amount=tarjeta, qty=1),
        TicketLine(label="Total ventas", amount=total_ventas, qty=1),
        TicketLine(label="Retiros", amount=-retiros if retiros else 0, qty=1),
        TicketLine(label="Caja esperada", amount=caja_esperada, qty=1),
        TicketLine(label="Caja declarada", amount=caja_declarada, qty=1),
        TicketLine(label="Diferencia", amount=diferencia, qty=1),
    ]

    if diferencia > 0:
        estado_caja = f"SOBRANTE: {format_cop(diferencia)}"
    elif diferencia < 0:
        estado_caja = f"FALTANTE: {format_cop(diferencia)}"
    else:
        estado_caja = "CUADRADO ($0)"

    obs = (getattr(cierre, "obs_cierre", None) or "").strip()
    footer_parts = [estado_caja]
    if obs:
        footer_parts.append(f"Obs: {obs}")
    footer_note = "\n".join(footer_parts)

    return TicketData(
        title=title,
        reference=str(getattr(cierre, "pk", "")),
        responsible=responsible,
        lines=lines,
        total=None,
        footer_note=footer_note,
        created_at=timestamp,
        open_drawer=open_drawer,
        show_amounts=True,
        show_total=False,
        signature_line="firma:  _______________________",
        kind="cierre",
    )
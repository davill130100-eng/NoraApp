from dataclasses import dataclass, replace
import logging
from typing import Optional

from django.conf import settings
from escpos.printer import Win32Raw

from Nora.models import ConfiguracionPOS

from .formatter import build_ticket_commands
from .types import TicketData

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PrintResult:
    ok: bool          # True si no hubo fallo de hardware/spooler (incluye omitido por config)
    printed: bool     # True solo si se envió realmente a la impresora
    skipped: bool     # True si se omitió por estar desactivado en ConfiguracionPOS
    reason: str = ""  # "disabled" | "printer_error" | ""


_KIND_TO_PRINT_FLAG = {
    "comanda": "imprimir_comandas",
    "cuenta": "imprimir_cuentas",
    "retiro": "imprimir_retiros",
    "cierre": "imprimir_cierres",
}


def _infer_kind(ticket: TicketData, explicit_kind: Optional[str] = None) -> str:
    if explicit_kind:
        return explicit_kind.strip().lower()

    ticket_kind = getattr(ticket, "kind", None)
    if ticket_kind and ticket_kind != "generic":
        return str(ticket_kind).strip().lower()

    title = (ticket.title or "").upper()
    if "COMANDA" in title:
        return "comanda"
    if "RETIRO" in title:
        return "retiro"
    if "CIERRE" in title:
        return "cierre"
    if "CUENTA" in title or "FACTURA" in title:
        return "cuenta"
    return "generic"


def _get_pos_config() -> Optional[ConfiguracionPOS]:
    try:
        return ConfiguracionPOS.get_solo()
    except Exception:
        logger.exception("No se pudo leer ConfiguracionPOS; se usa comportamiento por defecto.")
        return None


def _apply_drawer_config(ticket: TicketData, kind: str, config: Optional[ConfiguracionPOS]) -> TicketData:
    if config is None:
        return ticket
    if kind == "retiro" and not bool(getattr(config, "abrir_cajon_en_retiros", True)):
        return replace(ticket, open_drawer=False)
    if kind == "cierre" and not bool(getattr(config, "abrir_cajon_en_cierres", True)):
        return replace(ticket, open_drawer=False)
    return ticket


def print_ticket_with_status(
    ticket: TicketData,
    printer_name: str | None = None,
    kind: Optional[str] = None,
) -> PrintResult:
    resolved_kind = _infer_kind(ticket, kind)
    config = _get_pos_config()

    flag_attr = _KIND_TO_PRINT_FLAG.get(resolved_kind)
    if config is not None and flag_attr:
        if not bool(getattr(config, flag_attr, True)):
            logger.info(
                "Impresión omitida por configuración para ticket #%s (kind=%s)",
                ticket.reference,
                resolved_kind,
            )
            return PrintResult(ok=True, printed=False, skipped=True, reason="disabled")

    effective_ticket = _apply_drawer_config(ticket, resolved_kind, config)

    name = printer_name or settings.POS_PRINTER["NAME"]
    printer = None
    try:
        printer = Win32Raw(name)
        build_ticket_commands(printer, effective_ticket)
        return PrintResult(ok=True, printed=True, skipped=False, reason="")
    except Exception:
        logger.exception("Fallo imprimiendo ticket #%s en %s", ticket.reference, name)
        return PrintResult(ok=False, printed=False, skipped=False, reason="printer_error")
    finally:
        if printer is not None:
            try:
                printer.close()
            except Exception:
                pass


def print_ticket(
    ticket: TicketData,
    printer_name: str | None = None,
    kind: Optional[str] = None,
) -> bool:
    """Compatibilidad hacia atrás: devuelve True solo si se envió a la impresora."""
    return print_ticket_with_status(ticket, printer_name=printer_name, kind=kind).printed
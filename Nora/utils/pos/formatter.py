from django.conf import settings


def format_cop(amount: int | str) -> str:
    try:
        value = int(amount)
    except (TypeError, ValueError):
        value = 0

    sign = "-" if value < 0 else ""
    formatted = f"{abs(value):,}".replace(",", ".")
    return f"{sign}${formatted}"


def format_row(left: str, right: str, cols: int = 32) -> str:
    right = right[:cols]
    left_max = max(0, cols - len(right) - 1)
    left = left[:left_max]
    spaces = " " * max(1, cols - len(left) - len(right))
    return f"{left}{spaces}{right}\n"


def build_ticket_commands(printer, ticket) -> None:
    cfg = settings.POS_PRINTER
    cols = cfg.get("COLS", 32)

    # Nombre del negocio: centro, bold + 2 espacios debajo
    printer.set(align="center", bold=True, width=2, height=2)
    printer.text(f"{cfg.get('BUSINESS_NAME', 'NEGOCIO')}\n\n\n")

    # Title: centro, bold + 1 espacio debajo
    printer.set(align="center", bold=True, width=1, height=1)
    printer.text(f"{ticket.title}\n\n")

    # Datos de cabecera
    printer.set(align="left", bold=False, width=1, height=1)
    printer.text(f"Ref: #{ticket.reference}\n")
    if ticket.responsible:
        printer.text(f"Responsable: {ticket.responsible}\n")
    if ticket.created_at:
        printer.text(f"Fecha: {ticket.created_at:%d/%m/%Y %H:%M}\n")
    printer.text("-" * cols + "\n")

    # Líneas: con montos (recibo/cuenta) o solo cantidad y producto (comanda)
    for line in ticket.lines:
        label = f"{line.qty}x {line.label}" if line.qty > 1 else line.label
        if ticket.show_amounts and line.amount is not None:
            printer.text(format_row(label, format_cop(line.amount), cols))
        else:
            printer.text(f"{label[:cols]}\n")

    printer.text("-" * cols + "\n")

    if ticket.signature_line:
        printer.set(align="left", bold=False)
        printer.text("\n")
        printer.text(f"{ticket.signature_line[:cols]}\n\n")
    elif ticket.show_amounts and ticket.show_total and ticket.total is not None:
        printer.set(align="right", bold=True)
        printer.text(format_row("TOTAL", format_cop(ticket.total), cols))

    if ticket.footer_note:
        printer.set(align="left", bold=True)
        printer.text(f"\n{ticket.footer_note}\n")

    printer.text(" \n\n")

    if cfg.get("CUT_PAPER", False):
        try:
            printer.cut()
        except Exception:
            pass

    if ticket.open_drawer:
        printer._raw(b"\x1b\x70\x00\x19\xfa")
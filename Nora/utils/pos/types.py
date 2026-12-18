from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class TicketLine:
    label: str
    amount: int | None = None
    qty: int = 1


@dataclass(frozen=True)
class TicketData:
    title: str
    reference: str
    responsible: str = ""
    lines: list[TicketLine] = field(default_factory=list)
    total: int | None = None
    footer_note: str = ""
    created_at: datetime | None = None
    open_drawer: bool = True
    show_amounts: bool = True
    show_total: bool = True
    signature_line: str = ""
    kind: str = "generic"  # "comanda" | "cuenta" | "retiro" | "cierre" | "generic"
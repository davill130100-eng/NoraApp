from decimal import Decimal, InvalidOperation


def replace_comma(valor):
    try:
        if not valor:
            return None

        return Decimal(valor.replace(',', '.'))

    except (InvalidOperation, AttributeError):
        return None

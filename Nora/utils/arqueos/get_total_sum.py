from decimal import Decimal

from django.db.models import Sum


def calc(
    modelo,
    campo_total: str,
    fecha_inicio,
    fecha_fin,
    campo_estado: str | None = None,
    valor_estado: int | str | None = None,
) -> Decimal:
    """
    Calcula la sumatoria de un campo para un modelo dentro de un rango de fechas.

    La consulta filtra por el campo ``creado_en`` entre ``fecha_inicio`` y
    ``fecha_fin``. Adicionalmente, permite aplicar un filtro opcional por
    estado u otro campo similar.

    Args:
        modelo:
            Modelo de Django sobre el que se realizará la consulta.
        campo_total (str):
            Nombre del campo numérico que será sumado.
        fecha_inicio (datetime):
            Fecha y hora inicial del rango de búsqueda.
        fecha_fin (datetime):
            Fecha y hora final del rango de búsqueda.
        campo_estado (str | None, optional):
            Nombre del campo utilizado para filtrar por estado.
            Por defecto es ``None``.
        valor_estado (int | str | None, optional):
            Valor que debe tener ``campo_estado``.
            Debe proporcionarse junto con ``campo_estado``.
            Por defecto es ``None``.

    Returns:
        Decimal:
            Valor total de la suma. Si no existen registros, retorna
            ``Decimal("0")``.

    Raises:
        ValueError:
            - Si solo se proporciona ``campo_estado`` o ``valor_estado``.
            - Si ``campo_total`` es una cadena vacía.
    """
    if not campo_total:
        raise ValueError("El nombre del campo a sumar es obligatorio.")

    if (campo_estado is None) != (valor_estado is None):
        raise ValueError(
            "Debe proporcionar 'campo_estado' y 'valor_estado' conjuntamente."
        )

    filtros = {
        "creado_en__range": (fecha_inicio, fecha_fin),
    }

    if campo_estado is not None:
        filtros[campo_estado] = valor_estado

    total = (
        modelo.objects.filter(**filtros)
        .aggregate(total=Sum(campo_total))
        .get("total")
    )

    return total or Decimal("0")

from datetime import datetime
from django.utils.timezone import make_aware, now


def get(fecha_inicio: str | None, fecha_fin: str | None) -> tuple[datetime, datetime]:
    """
    Convierte un rango de fechas recibido como cadenas en objetos datetime con zona horaria.

    Si ambos parámetros son nulos o cadenas vacías, se utiliza la fecha actual
    para ambos valores.

    Args:
        fecha_inicio (str | None):
            Fecha inicial en formato ``YYYY-MM-DD``.
        fecha_fin (str | None):
            Fecha final en formato ``YYYY-MM-DD``.

    Returns:
        tuple[datetime, datetime]:
            Una tupla con:
                - fecha_inicio: inicio del día.
                - fecha_fin: fin del día (23:59:59.999999).

    Raises:
        ValueError:
            - Si alguna fecha no tiene el formato ``YYYY-MM-DD``.
            - Si la fecha inicial es mayor que la fecha final.
    """

    #hoy = localtime(now()).date()  

    fecha_inicio = (fecha_inicio or "").strip()
    fecha_fin = (fecha_fin or "").strip()

    # Si ambas vienen vacías, usar la fecha de hoy.
    if not fecha_inicio and not fecha_fin:
        hoy = now().date().strftime("%Y-%m-%d")
        fecha_inicio = hoy
        fecha_fin = hoy

    try:
        fecha_inicio_dt = make_aware(
            datetime.strptime(fecha_inicio, "%Y-%m-%d")
        )
        fecha_fin_dt = make_aware(
            datetime.strptime(fecha_fin, "%Y-%m-%d")
        ).replace(
            hour=23,
            minute=59,
            second=59,
            microsecond=999999,
        )
    except ValueError as exc:
        raise ValueError(
            "Las fechas deben tener el formato 'YYYY-MM-DD'."
        ) from exc

    if fecha_inicio_dt > fecha_fin_dt:
        raise ValueError(
            "'fecha_inicio' no puede ser mayor que 'fecha_fin'."
        )

    return fecha_inicio_dt, fecha_fin_dt

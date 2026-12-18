from datetime import datetime, time, timedelta
from django.db.models import Model
from django.utils.timezone import get_current_timezone, localtime, make_aware, now

def has_today_record(model: type[Model]) -> bool:
    """
    - Verifica si existe al menos un registro creado durante el día actual
    en la zona horaria configurada en Django.
    """
    if not isinstance(model, type) or not issubclass(model, Model):
        raise TypeError(
            "[validate_base_today.verify]: El parámetro 'model' debe ser una clase que herede de django.db.models.Model."
        )

    if "creado_en" not in {field.name for field in model._meta.fields}:
        raise AttributeError(
            f"[validate_base_today.verify]: El modelo '{model.__name__}' no contiene el campo 'creado_en'."
        )

    tz = get_current_timezone()
    today = localtime(now(), tz).date()

    start = make_aware(datetime.combine(today, time.min), tz)
    next_day = make_aware(datetime.combine(today + timedelta(days=1), time.min), tz)

    return model.objects.filter(creado_en__gte=start, creado_en__lt=next_day).exists()

def get_date_range(fecha_inicio: str | None, fecha_fin: str | None) -> tuple[datetime, datetime]:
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

def get_records_in_date_range(query_config : dict = {}):
    '''
    Obtiene los registros coincidentes en el rango de fecha asignado.

    Args:
        dict:
            query_config: Diccionario con la configuracion del rango de fechas y registros.
    
    Returns:
        dict:
            Registros filtrados por el rango.

    Raises:
        ValueError: Si la configuracion del diccionario no es valida.
    '''
    if not query_config:
        raise ValueError(
            "query_date_range.calc: Se requiere un diccionario con los argumentos validos"
        )

    if not query_config.get('start') or not query_config.get('end'):
        raise ValueError(
            "query_date_range.calc: Se requieren fecha inicial y fecha final"
        )

    starts_at = datetime.strptime(query_config['start'], '%Y-%m-%d')
    end_at = (
        datetime.strptime(query_config['end'], '%Y-%m-%d')
        + timedelta(days=1)
        - timedelta(seconds=1)
    )

    return query_config['data'].filter(
        creado_en__range=[starts_at, end_at]
    )
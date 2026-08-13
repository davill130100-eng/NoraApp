from datetime import datetime
from django.db.models import Model
from django.utils.timezone import localtime, make_aware, now


def verify(model: type[Model]) -> bool:
    """
    Verifica si existe al menos un registro creado durante el día actual.

    El rango evaluado comprende desde las 00:00:00 hasta las 23:59:59.999999
    de la fecha actual, utilizando la zona horaria configurada en Django.

    Args:
        model: Modelo de Django sobre el cual se realizará la consulta.

    Returns:
        bool: ``True`` si existe al menos un registro creado hoy;
        de lo contrario ``False``.

    Raises:
        TypeError: Si ``model`` no es una clase de Django que herede de ``Model``.
        AttributeError: Si el modelo no contiene el campo ``creado_en``.
    """
    if not isinstance(model, type) or not issubclass(model, Model):
        raise TypeError(
            "El parámetro 'model' debe ser una clase que herede de django.db.models.Model."
        )

    if "creado_en" not in {field.name for field in model._meta.fields}:
        raise AttributeError(
            f"El modelo '{model.__name__}' no contiene el campo 'creado_en'."
        )

    today = localtime(now()).date()

    start = make_aware(datetime.combine(today, datetime.min.time()))
    end = make_aware(datetime.combine(today, datetime.max.time()))

    return model.objects.filter(creado_en__range=(start, end)).exists()
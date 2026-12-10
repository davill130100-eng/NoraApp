from decimal import Decimal, InvalidOperation

BARRAS_CODIGOS = {100, 101, 102, 103, 104, 105}
BARRAS_OFFSET = 99

class mesa_manager:
    """
    Resuelve el número original de mesa/barra y retorna
    la instancia correspondiente del modelo Mesa.
    """

    @staticmethod
    def resolve_original_num(mesa_id=None, es_barra=None, fallback_numero_mesa=None):
        candidato = mesa_id if mesa_id not in (None, "") else fallback_numero_mesa
        if candidato in (None, ""):
            return None

        try:
            valor = int(str(candidato).strip())
        except (TypeError, ValueError):
            return None

        if es_barra is True:
            if valor in BARRAS_CODIGOS:
                return valor
            if 1 <= valor <= len(BARRAS_CODIGOS):
                return valor + BARRAS_OFFSET
            return valor

        return valor

    @classmethod
    def get_instance(
        cls,
        model,
        mesa_id=None,
        es_barra=None,
        fallback_numero_mesa=None,
        campo_numero="numero_mesa",
        strict=False,
    ):
        numero_original = cls.resolve_original_num(
            mesa_id=mesa_id,
            es_barra=es_barra,
            fallback_numero_mesa=fallback_numero_mesa,
        )
        if numero_original is None:
            if strict:
                raise ValueError("No se pudo determinar un número de mesa o barra válido.")
            return None

        filtro = {campo_numero: numero_original}
        mesa = model.objects.filter(**filtro).first()

        if mesa is None and strict:
            raise model.DoesNotExist(
                f"No existe {model.__name__} con {campo_numero}={numero_original}."
            )

        return mesa

class pedido_associate:
    """
    Verifica si un número de pedido ya se encuentra asociado
    a una mesa o barra con estado_mesa == 1 (ocupada).
    """

    @staticmethod
    def _resolver_numero_barra(numero_pedido_val, es_barra=False):
        if es_barra is True:
            if numero_pedido_val in BARRAS_CODIGOS:
                return numero_pedido_val
            if 1 <= numero_pedido_val <= len(BARRAS_CODIGOS):
                return numero_pedido_val + BARRAS_OFFSET
        return numero_pedido_val

    @staticmethod
    def _etiqueta_ubicacion(numero_mesa):
        if numero_mesa in BARRAS_CODIGOS:
            return f"Llevar {numero_mesa - BARRAS_OFFSET}"
        return f"Mesa {numero_mesa}"

    @classmethod
    def validate(
        cls,
        model_mesa,
        numero_pedido,
        es_barra=False,
        mesa_actual_pk=None,
        estado_ocupada=1,
        campo_pedido="pedido_asociado",
        campo_estado="estado_mesa",
        excluir_mesa_actual=True,
    ):
        """
        Retorna un dict con el resultado de la validación:
        - {"valido": True, "mesa_conflicto": None, "numero_pedido": int}
        - {"valido": False, "mesa_conflicto": <Mesa>, "numero_pedido": int, "error": str}
        """
        if numero_pedido in (None, ""):
            return {
                "valido": False,
                "mesa_conflicto": None,
                "numero_pedido": None,
                "error": "El número de pedido es obligatorio.",
            }

        try:
            numero_pedido_raw = int(str(numero_pedido).strip())
        except (TypeError, ValueError):
            return {
                "valido": False,
                "mesa_conflicto": None,
                "numero_pedido": None,
                "error": "El número de pedido no es válido.",
            }

        numero_pedido_val = cls._resolver_numero_barra(
            numero_pedido_raw,
            es_barra=es_barra,
        )

        filtros = {
            campo_pedido: numero_pedido_val,
            campo_estado: estado_ocupada,
        }

        qs = model_mesa.objects.filter(**filtros)
        if excluir_mesa_actual and mesa_actual_pk is not None:
            qs = qs.exclude(pk=mesa_actual_pk)

        mesa_conflicto = qs.first()
        if mesa_conflicto is not None:
            ubicacion = cls._etiqueta_ubicacion(mesa_conflicto.numero_mesa)
            return {
                "valido": False,
                "mesa_conflicto": mesa_conflicto,
                "numero_pedido": numero_pedido_val,
                "error": (
                    f"El pedido #{numero_pedido_val} ya está en uso en "
                    f"{ubicacion}."
                ),
            }

        return {
            "valido": True,
            "mesa_conflicto": None,
            "numero_pedido": numero_pedido_val,
            "error": None,
        }

class update_estado_mesa:
    """
    Alterna el estado de una instancia de Mesa según estado_cuenta
    y asocia o desasocia el número de pedido.
    """

    @classmethod
    def switch(
        cls,
        mesa,
        estado_cuenta,
        numero_pedido=None,
        usuario=None,
        guardar=True,
    ):
        try:
            estado_val = int(estado_cuenta)
        except (TypeError, ValueError) as exc:
            raise ValueError("El estado de la cuenta no es válido.") from exc

        if estado_val not in (0, 1):
            raise ValueError("Estado de cuenta no soportado.")

        pedido_val = None
        if estado_val == 1:
            if numero_pedido in (None, ""):
                raise ValueError("Falta el número de pedido para asociar a la mesa.")
            try:
                pedido_val = int(str(numero_pedido).strip())
            except (TypeError, ValueError) as exc:
                raise ValueError("El número de pedido a asociar no es válido.") from exc

        if mesa is None:
            raise ValueError("La instancia de mesa es obligatoria.")

        mesa.estado_mesa = estado_val

        if hasattr(mesa, "usuario") and usuario is not None and getattr(usuario, "is_authenticated", False):
            mesa.usuario = usuario

        if hasattr(mesa, "pedido_asociado"):
            mesa.pedido_asociado = pedido_val if estado_val == 1 else None

        if guardar:
            mesa.save()

        return mesa

def clean_decimals(valor):
    """
    Remueve los últimos 2 dígitos decimales si existen y retorna un int.
    Ejemplos:
      - 1500.00 / "1500.00" / Decimal("1500.00") -> 1500
      - 1234.56 -> 1234
      - 1234.5  -> 1234 (elimina el decimal existente al tener menos de 2)
      - 1234.567 -> 12345 (elimina los últimos 2 decimales "67" -> "1234.5" -> 1234)
    """
    if valor is None:
        return 0

    texto = str(valor).strip().replace(",", ".")

    try:
        dec = Decimal(texto)
    except InvalidOperation:
        return 0

    if not dec.is_finite():
        return 0

    # Si no tiene parte decimal significativa o no tiene punto decimal
    if "." not in texto:
        return int(dec)

    parte_entera, parte_decimal = texto.split(".", 1)
    parte_decimal_limpia = parte_decimal.rstrip("0")

    if not parte_decimal_limpia:
        return int(Decimal(parte_entera or "0"))

    # Quita hasta los últimos 2 caracteres de la parte decimal
    decimal_recortada = (
        parte_decimal_limpia[:-2] if len(parte_decimal_limpia) > 2 else ""
    )

    reconstruido = (
        f"{parte_entera or '0'}.{decimal_recortada}"
        if decimal_recortada
        else (parte_entera or "0")
    )

    return int(Decimal(reconstruido))


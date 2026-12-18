from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login as auth_login
from django.contrib import messages
from django.db import IntegrityError, connection, transaction
from django.db.models import F, ExpressionWrapper, DecimalField
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.timezone import  localtime, now, make_aware
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from .decorators import base_today_required

import json

from .forms import ConfiguracionPOSForm
from .models import Producto, Grupo, Mesa, Pedido, PedidoProducto, Base, Retiro, Cierre, UnidadMedida, TipoInsumo, Insumo, MovimientoInsumo, ProductoInsumo, ConfiguracionPOS

from .utils.login import auth_form
from .utils.pedidos import pedidos_utils
from .utils.arqueos import get_total_sum

from .utils.pos.adapters import pedido_to_ticket, retiro_to_ticket, cierre_to_ticket
from .utils.pos.transport import print_ticket, print_ticket_with_status

from .utils.dates import has_today_record, get_records_in_date_range, get_date_range
from .utils.charts import calculate_daily_total, calculate_daily_typesales_percentages, calculate_daily_totals_by_typesales, get_top_selling_products_today, _calculate_stock_products
from .utils.validations import is_user_or_staff

from .utils.validation import monto_observation_required
from .utils.normalice import decimal_normalizer

#HELPERS
def _emitir_y_notificar_ticket_pedido(
    request,
    pedido,
    productos,
    mesa,
    *,
    is_comanda: bool,
    accion_ok: str,
    accion_skip: str,
    accion_error: str,
    created_at=None,
):
    ticket = pedido_to_ticket(
        pedido=pedido,
        productos_a_crear=productos,
        mesa=mesa,
        responsible=request.user.get_username() if request.user.is_authenticated else "",
        is_comanda=is_comanda,
        created_at=created_at,
    )
    kind = "comanda" if is_comanda else "cuenta"
    res = print_ticket_with_status(ticket, kind=kind)

    ref = getattr(pedido, "numero_pedido", getattr(pedido, "pk", ""))
    if res.printed:
        messages.success(request, f"Pedido #{ref}: {accion_ok}.")
    elif res.skipped:
        messages.info(request, f"Pedido #{ref}: {accion_skip}.")
    else:
        messages.warning(request, f"Pedido #{ref}: {accion_error}.")

    return res

#CONSTANTES
TODAY_NOW_LOCAL = timezone.localtime(timezone.now())
MEDIOS_PAGO_COBRO = (2, 3, 4, 5)

# ?? Finalizado
# **=======================
# **LOGIN
# **=======================
def login(request):
    try:
        if request.method == 'POST':

            form = auth_form.CustomAuthenticationForm(
                request,
                data=request.POST
            )

            if form.is_valid():

                user = form.get_user()
                auth_login(request, user)

                if has_today_record(Base):

                    messages.success(
                        request,
                        f'Bienvenido {user.username}'
                    )

                    return redirect('index')
            
                messages.warning(
                    request,
                    'Es necesario ingresar el Monto para continuar.'
                )

                return redirect('agregar_base')

        else:
            form = auth_form.CustomAuthenticationForm()

    except Exception as e:
        return render(
            request,
            'errores/error_general.html',
            {'error_message': str(e)}
        )

    return render(
        request,
        'registration/login.html',
        {'form': form}
    )

# ?? Finalizado
# **=======================
# **PRINCIPAL
# **=======================
@login_required
@base_today_required
def index(request):
    try:

        if request.method == 'GET':

            total_venta_del_dia = calculate_daily_total(
                Pedido, 
                "creado_en", 
                "total_pedido"
            )

            total_retiros_del_dia = calculate_daily_total(
                Retiro,
                "creado_en",
                "retiro_monto"
            )

            total_base_hoy = calculate_daily_total(
                Base,
                "creado_en",
                "base_dia"
            )

            porcentajes_por_medio_pago = calculate_daily_typesales_percentages(
                Pedido,
                "creado_en",
                "total_pedido",
                "estado_pedido",
                [2, 3, 4, 5]
            )

            totales_por_estado = calculate_daily_totals_by_typesales(
                Pedido,
                "creado_en",
                "total_pedido",
                "estado_pedido",
                [2, 3, 4, 5]
            )

            top_tres_prods_mas_vendidos = get_top_selling_products_today(
                pedido_producto_model=PedidoProducto
            )

            stock_productos = _calculate_stock_products(
                producto_model=Producto,
                producto_insumo_model=ProductoInsumo,
                campo_stock_insumo="stock",
            )

            top_proximos_agotarse = [
                item for item in stock_productos
                if 0 < item["unidades_disponibles"] <= 3
            ][:3]

            top_agotados = [
                item for item in stock_productos
                if item["unidades_disponibles"] <= 0
            ][:3]

            context = {
                'fecha_actual': TODAY_NOW_LOCAL,
                'total_pedidos_hoy': total_venta_del_dia,
                'total_base_hoy': total_base_hoy,
                'total_retiros_del_dia': total_retiros_del_dia,
                'porcentajes': porcentajes_por_medio_pago,
                'totales': totales_por_estado,
                'top_tres_prods_mas_vendidos': top_tres_prods_mas_vendidos,
                'top_proximos_agotarse': top_proximos_agotarse,
                'top_agotados': top_agotados
            }
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'index/index.html', context)

# ?? Finalizado
# **=======================
# **BARRA
# **=======================
@login_required
@base_today_required
def barra(request):
    try:

        if request.method == 'GET':

            mesas = Mesa.objects.all().order_by('numero_mesa')
            barras = [100, 101, 102, 103, 104, 105]

            for mesa in mesas:
                if mesa.numero_mesa in barras:
                    mesa.numero_barra = mesa.numero_mesa - 99
                else:
                    mesa.numero_barra = None

            context = {
                'mesas' : mesas,
                'barras' : barras,
            }
        
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'barra/barra.html', context)  
    
@login_required
@base_today_required
def obtener_mesas(request):
    try:

        if request.method == 'GET':

            mesas = Mesa.objects.all().order_by('numero_mesa')[:25]
            data = []

            for mesa in mesas:

                pedido = Pedido.objects.filter(numero_pedido=mesa.pedido_asociado).first() if mesa.pedido_asociado else None

                data.append({
                    'numero_mesa': mesa.numero_mesa,
                    'estado_mesa': mesa.estado_mesa,
                    'responsable': pedido.usuario.username if pedido else "?",
                    'total_pedido': pedido.total_pedido if pedido else 0,
                    'pedido_asociado': mesa.pedido_asociado if mesa.pedido_asociado else None
                })

            return JsonResponse({'mesas': data})
    
    except Exception as e:

        messages.error(request, f'Error al obtener las mesas: {str(e)}')

        return JsonResponse({'error': str(e)}, status=500)

# ?? Finalizados
# **=======================
# **BASES
# **=======================
@login_required
@base_today_required
def gestionar_bases(request):
    try:

        if request.method == 'GET':

            fecha_inicio = request.GET.get('fecha_inicio')
            fecha_fin = request.GET.get('fecha_fin')

            if fecha_inicio and fecha_fin:

                registros_de_bases = get_records_in_date_range({
                    'start': fecha_inicio,
                    'end': fecha_fin,
                    'data': Base.objects.all()
                })

            else:
                
                registros_de_bases = Base.objects.all().order_by('-creado_en')[:100]

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render (request,'bases/gestionar_bases.html', {'bases': registros_de_bases})
    
@login_required
def agregar_base(request):
    try:
        existe_base = has_today_record(Base)

        if request.method == 'POST':
            monto = request.POST.get('base_dia')
            observacion = request.POST.get('base_observacion')

            if has_today_record(Base):
                messages.warning(request, 'Ya existe una base para el dia hoy')
                return redirect('index')

            try:
                if monto_observation_required.verify(
                    monto, observacion, False, True
                ):
                    base = Base(
                        base_dia=monto,
                        base_observacion=observacion,
                        usuario=request.user,
                    )
                    base.save()

                    messages.success(request, f'Bienvenido {request.user}')
                    return redirect('index')

            except (ValueError, TypeError) as e:
                messages.error(request, f'Error: {str(e)}')
                return redirect('agregar_base')

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'bases/agregar_base.html', {'existe_base': existe_base})

@login_required
@base_today_required
def editar_base(request, base_id):
    try:
        base = get_object_or_404(Base, id=base_id)

        if request.method == 'POST':
            monto = request.POST.get('base_dia')
            observacion = request.POST.get('base_observacion')

            try:
                if monto_observation_required.verify(
                    monto, observacion
                ):
                    base.base_dia = monto
                    base.base_observacion = observacion
                    base.usuario = request.user
                    base.actualizado_en = TODAY_NOW_LOCAL

                    base.save()

                    messages.success(request, f'Base actualizada en ${monto}')
                    return redirect('gestionar_bases')

            except (ValueError, TypeError) as e:
                messages.error(request, f'Error: {str(e)}')
                return redirect('editar_base', base_id=base_id)

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'bases/editar_base.html', {'base': base})

# !!contemplar busqueda de retiros por id (ref)
# **=======================
# **RETIROS DE CAJA
# **=======================
@login_required
@base_today_required
def gestionar_retiros(request):
    try:

        if request.method == 'GET':

            fecha_inicio = request.GET.get('fecha_inicio')
            fecha_fin = request.GET.get('fecha_fin')

            if fecha_inicio and fecha_fin:
                
                query_date_config = {
                    'start': fecha_inicio,
                    'end': fecha_fin,
                    'data': Retiro.objects.all()
                }

                retiros = get_records_in_date_range(query_date_config)

            else:
                retiros = Retiro.objects.all().order_by('-creado_en')[:100]

    except Exception as e:
        return render(
            request,
            'errores/error_general.html',
            {'error_message': str(e)}
        )

    return render(
        request,
        'retiros/gestionar_retiros.html',
        {'retiros': retiros}
    )

@login_required
@base_today_required
def agregar_retiro(request):
    try:
        if request.method == "POST":
            monto_raw = request.POST.get("retiro_monto")
            observacion = (request.POST.get("retiro_observacion") or "").strip()

            try:
                if monto_observation_required.verify(monto_raw, observacion, True):
                    monto = int(monto_raw)

                    retiro = Retiro(
                        retiro_monto=monto,
                        retiro_observacion=observacion,
                        usuario=request.user,
                    )
                    retiro.save()

                    ticket = retiro_to_ticket(
                        retiro=retiro,
                        usuario=request.user,
                        open_drawer=True,
                    )
                    resultado = print_ticket_with_status(ticket, kind="retiro")

                    if resultado.printed:
                        messages.success(
                            request,
                            f'Retiro "{observacion}" guardado.',
                        )
                    elif resultado.skipped:
                        messages.info(
                            request,
                            f'Retiro #{retiro.id} guardado (impresión de retiros desactivada).',
                        )
                    else:
                        messages.warning(
                            request,
                            f'Retiro #{retiro.id} guardado, pero no se pudo imprimir.',
                        )

                    return redirect("gestionar_retiros")

            except (ValueError, TypeError) as e:
                messages.error(request, f"Error: {str(e)}")
                return redirect("agregar_retiro")

    except Exception as e:
        return render(request, "errores/error_general.html", {"error_message": str(e)})

    return render(request, "retiros/agregar_retiro.html")

@login_required
@base_today_required
def editar_retiro(request, retiro_id):
    try:
        retiro = get_object_or_404(Retiro, id=retiro_id)

        if request.method == 'POST':

            monto = request.POST.get('retiro_monto')
            observacion = request.POST.get('retiro_observacion')

            try:
                if monto_observation_required.verify(monto, observacion, True):
                    
                    retiro.retiro_monto = int(monto)
                    retiro.retiro_observacion = observacion
                    retiro.usuario = request.user
                    retiro.actualizado_en = TODAY_NOW_LOCAL
                    retiro.save()

                    ticket = retiro_to_ticket(
                        retiro=retiro,
                        usuario=request.user,
                        open_drawer=True,
                        title="RETIRO DE CAJA (editado)",
                    )
                    resultado = print_ticket_with_status(ticket, kind="retiro")
                    
                    if resultado.printed:
                        messages.success(
                            request,
                            f'Retiro "{observacion}" guardado.',
                        )
                    elif resultado.skipped:
                        messages.info(
                            request,
                            f'Retiro #{retiro.id} guardado (impresión de retiros desactivada).',
                        )
                    else:
                        messages.warning(
                            request,
                            f'Retiro #{retiro.id} guardado, pero no se pudo imprimir.',
                        )

                    return redirect('gestionar_retiros')
            
            except (ValueError, TypeError) as e:

                messages.error(request, f'Error: {str(e)}')
                return redirect('editar_retiro', retiro_id=retiro_id)

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'retiros/editar_retiro.html', {'retiro': retiro})

@login_required
@base_today_required
def eliminar_retiro(request, retiro_id):
    try:
        retiro = get_object_or_404(Retiro, id=retiro_id)

        retiro.delete()

        messages.success(request, f'Retiro "{retiro.retiro_observacion}" eliminado.')

    except Exception as e:

        messages.error(request, f'Error: {str(e)}')

    return redirect('gestionar_retiros')

# **=======================
# **ARQUEO DE CAJA
# **=======================
@login_required
@base_today_required
def arqueo_caja(request):
    try:

        fecha_inicio, fecha_fin = get_date_range(
            request.GET.get("fecha_inicio"),
            request.GET.get("fecha_fin"),
        )

        #Sumatoria de valores por fecha asignada 
        total_base = get_total_sum.calc(
            modelo=Base,
            campo_total="base_dia",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )

        total_retiros = get_total_sum.calc(
            modelo=Retiro,
            campo_total="retiro_monto",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )

        total_efectivo = get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=2,
        )

        total_nequi = get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=3,
        )

        total_davip = get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=4,
        )

        # TODO: IMPLEMENTAR LA TOTALIZACION POR MEDIO DE PAGO: TARJETA
        # total_tarjeta = get_total_sum.calc(
        #     modelo=Pedido,
        #     campo_total="total_pedido",
        #     fecha_inicio=fecha_inicio,
        #     fecha_fin=fecha_fin,
        #     campo_estado="estado_pedido",
        #     valor_estado=5,
        # )

        total_ventas = total_efectivo + total_nequi + total_davip 

        total_caja = (total_base + total_efectivo) - total_retiros

        messages.info(request, f'Visualizando Arqueo de la fecha: {fecha_inicio.date()}')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'arqueos/arqueo_caja.html', {
        'total_base': total_base,
        'total_retiros': total_retiros,
        'total_ventas': total_ventas,
        'total_efectivo': total_efectivo,
        'total_nequi': total_nequi,
        'total_davip': total_davip,
        #'total_tarjeta': total_tarjeta,
        'total_caja': total_caja,
        'fecha_inicio': fecha_inicio.date(),
        'fecha_fin': fecha_fin.date(),
    })

# !! Contemplar filtrado de registros por id (ref)
# **=======================
# **CIERRES DE CAJA
# **=======================
@login_required
@base_today_required
def gestionar_cierres(request):
    try:

        if request.method == 'GET':

            fecha_inicio = request.GET.get('fecha_inicio')
            fecha_fin = request.GET.get('fecha_fin')

            if fecha_inicio and fecha_fin:
            
                query_date_config = {
                    'start': fecha_inicio,
                    'end': fecha_fin,
                    'data': Cierre.objects.all()
                }

                cierres = get_records_in_date_range(query_date_config)
            else:

                cierres = Cierre.objects.all().order_by('-creado_en')[:100]
            
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'cierres/gestionar_cierres.html', {
        'cierres': cierres,
    })

@login_required
@base_today_required
def agregar_cierre(request):
    try:
        today = localtime(now()).date()
        actual_date = today.strftime("%Y-%m-%d")

        fecha_inicio = make_aware(datetime.strptime(actual_date, "%Y-%m-%d"))
        fecha_fin = make_aware(datetime.strptime(actual_date, "%Y-%m-%d")).replace(
            hour=23, minute=59, second=59, microsecond=999999
        )

        # Sumatoria de valores por fecha asignada
        total_base = int(get_total_sum.calc(
            modelo=Base,
            campo_total="base_dia",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        ) or 0)

        total_retiros = int(get_total_sum.calc(
            modelo=Retiro,
            campo_total="retiro_monto",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        ) or 0)

        total_efectivo = int(get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=2,
        ) or 0)

        total_nequi = int(get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=3,
        ) or 0)

        total_davip = int(get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=4,
        ) or 0)

        total_tarjeta = int(get_total_sum.calc(
            modelo=Pedido,
            campo_total="total_pedido",
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            campo_estado="estado_pedido",
            valor_estado=5,
        ) or 0)

        total_ventas = total_efectivo + total_nequi + total_davip + total_tarjeta
        total_caja = (total_base + total_efectivo) - total_retiros

        if request.method == 'POST':
            us_caja_raw = request.POST.get('us_caja')
            obs_cierre = (request.POST.get('obs_cierre') or "").strip()

            if not us_caja_raw or us_caja_raw.strip() == "":
                messages.warning(request, 'El valor del monto es requerido')
                return redirect('agregar_cierre')

            us_caja = int(us_caja_raw)

            if us_caja < 0:
                messages.warning(request, f'El valor del monto "{us_caja}" no es valido.')
                return redirect('agregar_cierre')

            cierre = Cierre(
                base_cierre=total_base,
                retiros_cierre=total_retiros,
                vEfectivo_cierre=total_efectivo,
                vNequi_cierre=total_nequi,
                vDavip_cierre=total_davip,
                vTarjeta_cierre=total_tarjeta,
                vTotal_cierre=total_ventas,
                tCaja_cierre=total_caja,
                us_caja=us_caja,
                obs_cierre=obs_cierre,
                usuario=request.user,
            )
            cierre.save()

            ticket = cierre_to_ticket(
                cierre=cierre,
                usuario=request.user,
                open_drawer=True,
            )
            res = print_ticket_with_status(ticket, kind="cierre")

            if res.printed:
                messages.success(request, f"Cierre #{cierre.pk} guardado.")
            elif res.skipped:
                messages.info(request, f"Cierre #{cierre.pk} guardado (impresión desactivada).")
            else:
                messages.warning(request, f"Cierre #{cierre.pk} guardado, pero no se pudo imprimir.")

            return redirect('gestionar_cierres')

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'cierres/agregar_cierre.html', {
        'total_base': total_base,
        'total_retiros': total_retiros,
        'total_ventas': total_ventas,
        'total_efectivo': total_efectivo,
        'total_nequi': total_nequi,
        'total_davip': total_davip,
        'total_tarjeta': total_tarjeta,
        'total_caja': total_caja,
        'fecha_inicio': fecha_inicio.date(),
        'fecha_fin': fecha_fin.date(),
    })

@login_required
@base_today_required
def editar_cierre(request, cierre_id):
    try:
        cierre = get_object_or_404(Cierre, id=cierre_id)

        if request.method == "POST":
            us_caja_raw = (request.POST.get("us_caja") or "").strip()

            if not us_caja_raw:
                messages.warning(request, "El valor del monto es requerido.")
                return redirect("editar_cierre", cierre_id=cierre_id)

            try:
                us_caja = int(us_caja_raw)
            except (TypeError, ValueError):
                messages.warning(request, "El valor del monto no es válido.")
                return redirect("editar_cierre", cierre_id=cierre_id)

            if us_caja < 0:
                messages.warning(request, f'El valor del monto "{us_caja}" no es válido.')
                return redirect("editar_cierre", cierre_id=cierre_id)

            ahora_local = timezone.localtime(timezone.now())

            cierre.us_caja = us_caja
            cierre.actualizado_en = ahora_local
            if request.user.is_authenticated:
                cierre.usuario = request.user

            cierre.save(update_fields=["us_caja", "actualizado_en", "usuario"])

            ticket = cierre_to_ticket(
                cierre=cierre,
                usuario=request.user,
                open_drawer=False,
                title="CIERRE DE CAJA (editado)",
            )
            res = print_ticket_with_status(ticket, kind="cierre")
            
            if res.printed:
                messages.success(request, f"Cierre #{cierre.pk} guardado.")
            elif res.skipped:
                messages.info(request, f"Cierre #{cierre.pk} guardado (impresión desactivada).")
            else:
                messages.warning(request, f"Cierre #{cierre.pk} guardado, pero no se pudo imprimir.")

            return redirect("gestionar_cierres")

    except Exception as e:
        return render(request, "errores/error_general.html", {"error_message": str(e)})

    return render(
        request,
        "cierres/editar_cierre.html",
        {
            "cierre": cierre,
            "diferencia_actual": cierre.us_caja - cierre.tCaja_cierre,
        },
    )

# ?? Finalizados
# **=======================
# **GRUPOS
# **=======================
@login_required
@base_today_required
def gestionar_grupos(request):
    try:

        if request.method == 'GET':

            query = request.GET.get('q' , '')

            if query:
                    grupos = Grupo.objects.filter(nombre_grupo__icontains=query) 
            else:
                grupos = Grupo.objects.all().order_by('nombre_grupo')[:100]

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'gestion_productos/grupos/gestionar_grupos.html', {'grupos': grupos})

@login_required
@base_today_required
def agregar_grupo(request):
    try:

        if request.method == 'POST':

            nombre = request.POST.get('nombre_grupo')
            user = request.user

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del grupo es requerido')

                    return redirect('agregar_grupo')
                
                grupo = Grupo(
                    nombre_grupo=nombre,
                    usuario=user
                )

                grupo.save()

                messages.success(request, f'Grupo "{nombre}" agregado exitosamente.')

                return redirect('gestionar_grupos')
            
            except IntegrityError:

                messages.warning(request, f'Error: El grupo "{nombre}" ya existe')
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'gestion_productos/grupos/agregar_grupo.html')
    
@login_required
@base_today_required
def editar_grupo(request, grupo_id):
    try:

        grupo = get_object_or_404(Grupo, id=grupo_id)

        if request.method == 'POST':

            nombre = request.POST.get('nombre_grupo')
            usuario = request.user

            if not nombre or not nombre.strip():

                messages.warning(request, 'El nombre del grupo es requerido')

                return redirect('editar_grupo', grupo_id=grupo_id)

            if  nombre == grupo.nombre_grupo:

                messages.warning(request, f'Error: El grupo "{nombre}" ya existe')

                return redirect('editar_grupo', grupo_id=grupo_id)
            
            grupo.nombre_grupo = nombre
            grupo.usuario = usuario
            grupo.actualizado_en = timezone.now()

            grupo.save()

            messages.success(request, f'Grupo "{nombre}" actualizado exitosamente.')

            return redirect('gestionar_grupos')
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'gestion_productos/grupos/editar_grupo.html', {'grupo': grupo})

@login_required
@base_today_required
def eliminar_grupo(request, grupo_id):
    try:

        grupo = get_object_or_404(Grupo, id=grupo_id)

        grupo.delete()

        messages.success(request, f'Grupo "{grupo.nombre_grupo}" eliminado exitosamente.{request.method}')

    except Exception as e:
    
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return redirect('gestionar_grupos')

# ?? Finalizados
# **=======================
# **MESAS
# **=======================
@login_required
@base_today_required
def gestionar_mesas(request):
    try:

        query = request.GET.get('q' , '')

        if query:

            mesas = Mesa.objects.filter(numero_mesa__icontains=query)
        else:
            mesas = Mesa.objects.all().order_by('-numero_mesa')[:50]

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'mesas/gestionar_mesas.html', {'mesas': mesas})

@login_required
@base_today_required
def agregar_mesa(request):
    try:

        if request.method == 'POST':

            numero = request.POST.get('numero_mesa')  

            try:

                if not numero or not numero.strip():

                    messages.warning(request, 'El número de mesa es requerido.')
                   
                    return redirect('agregar_mesa')
                
                numero = int(numero)

                if numero <= 0:

                    messages.warning(request, f'El número "{numero}" no es valido para una mesa.')
                                       
                    return redirect('agregar_mesa')

                mesa = Mesa(
                    numero_mesa=numero,
                    estado_mesa=0,
                    usuario=request.user
                )

                mesa.save()

                messages.success(request, f'Mesa numero "{numero}" agregada exitosamente.')

                return redirect('gestionar_mesas')
            
            except IntegrityError:

                messages.warning(request, f'Error: La mesa número "{numero}" ya existe')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'mesas/agregar_mesa.html')
    
@login_required
@base_today_required
def editar_mesa(request, mesa_id):
    try:

        mesa = get_object_or_404(Mesa, id=mesa_id)

        if request.method == 'POST':

            numero = request.POST.get('numero_mesa')

            if not numero or not numero.strip():

                messages.warning(request, "El número de mesa es requerido")

                return redirect('editar_mesa', mesa_id=mesa_id)
            
            numero = int(numero)

            if numero <= 0:

                messages.warning(request, f'El número "{numero}" no es valido para una mesa')

                return redirect('editar_mesa', mesa_id=mesa_id)

            if numero == mesa.numero_mesa:

                messages.warning(request, f'Error: La mesa número "{numero}" ya existe')

                return redirect('editar_mesa', mesa_id=mesa_id)
                
            
            mesa.numero_mesa = numero
            mesa.usuario = request.user
            mesa.actualizado_en = timezone.now()

            mesa.save()

            messages.success(request, f'Mesa número "{numero}" actualizada exitosamente.')

            return redirect('gestionar_mesas')
            
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'mesas/editar_mesa.html', {'mesa': mesa})

@login_required
@base_today_required
def eliminar_mesa(request, mesa_id):
    try:

        mesa = get_object_or_404(Mesa, id=mesa_id)

        mesa.delete()

        messages.success(request, f'Mesa número "{mesa.numero_mesa}" eliminada exitosamente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return redirect('gestionar_mesas')

# ?? Finalizados
# **=======================
# **INVENTARIOS
# **=======================
@login_required
@base_today_required
def gestionar_inventarios(request):
    try:
        if request.method == 'GET':
            pass

    except Exception as e:
    
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'inventarios/principal.html')

# **UNIDADES MEDIDA
@login_required
@base_today_required
def gestionar_unidades_medida(request):
    try:

        if request.method == 'GET':

            query = request.GET.get('q' , '')
    
            if query:
    
                unid_med = UnidadMedida.objects.filter(nombre__icontains=query)
            else:
                unid_med = UnidadMedida.objects.all().order_by('nombre')[:50]
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'inventarios/unidades/gestionar_unidades.html', {'unidades': unid_med})

@login_required
@base_today_required
def agregar_unidad(request):
    try:

        if request.method == 'POST':

            nombre = request.POST.get('nombre_unidad')
            abreviatura = request.POST.get('abreviatura_unidad')

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre de la unidad de medida es requerido.')
                   
                    return redirect('agregar_unidad')
                
                if not abreviatura or not abreviatura.strip():
                
                    messages.warning(request, 'la abreviatura de la unidad de medida es requerida.')
                    
                    return redirect('agregar_unidad')
                
                unidad = UnidadMedida(
                    nombre=nombre,
                    abreviatura=abreviatura,
                    usuario=request.user
                )

                unidad.save()

                messages.success(request, f'La unidad de medida "{nombre}" fue agregada exitosamente.')

                return redirect('gestionar_unidades')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre o abreviatura de la unidad no puede ser una ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'inventarios/unidades/agregar_unidad.html')

@login_required
@base_today_required
def editar_unidad(request, unidad_id):
    try:

        unidad = get_object_or_404(UnidadMedida, id=unidad_id)

        if request.method == 'POST':

            nombre = request.POST.get('nombre_unidad')
            abreviatura = request.POST.get('abreviatura_unidad')

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre de la unidad de medida es requerido.')
                   
                    return redirect('editar_unidad', unidad_id=unidad_id)

                
                if not abreviatura or not abreviatura.strip():
                
                    messages.warning(request, 'la abreviatura de la unidad de medida es requerida.')
                    
                    return redirect('editar_unidad', unidad_id=unidad_id)

                unidad.nombre=nombre
                unidad.abreviatura=abreviatura
                unidad.usuario=request.user
                unidad.actualizado_en = timezone.now()

                unidad.save()

                messages.success(request, f'La unidad de medida "{nombre}" fue actualizada exitosamente.')

                return redirect('gestionar_unidades')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre o abreviatura de la unidad no puede ser una ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'inventarios/unidades/editar_unidad.html', {'unid_med': unidad})

@login_required
@base_today_required
def eliminar_unidad(request, unidad_id):
    try:

        unidad = get_object_or_404(UnidadMedida, id=unidad_id)

        unidad.delete()

        messages.success(request, f'La unidad de medida "{unidad.nombre}" fue eliminada exitosamente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return redirect('gestionar_unidades')

# **TIPOS INSUMO
@login_required
@base_today_required
def gestionar_tipos_insumo(request):
    try:

        if request.method == 'GET':

            query = request.GET.get('q' , '')
    
            if query:
    
                tip_insumo = TipoInsumo.objects.filter(nombre__icontains=query)
            else:
                tip_insumo = TipoInsumo.objects.all().order_by('nombre')[:100]
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'inventarios/tipos_insumo/gestionar_tipos_insumo.html', {'tipos_insumo': tip_insumo})

@login_required
@base_today_required
def agregar_tipo_insumo(request):
    try:

        if request.method == 'POST':

            nombre = request.POST.get('nombre_tipo_insumo')

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del tipo de insumo es requerido.')
                   
                    return redirect('agregar_tipo_insumo')
                
                tp_insumo = TipoInsumo(
                    nombre=nombre,
                    usuario=request.user
                )

                tp_insumo.save()

                messages.success(request, f'El tip ode insumo "{nombre}" fue agregado exitosamente.')

                return redirect('gestionar_tipos_insumo')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre del tipo de insumo no puede ser uno ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'inventarios/tipos_insumo/agregar_tipo_insumo.html')

@login_required
@base_today_required
def editar_tipo_insumo(request, tp_insumo_id):
    try:

        tp_insumo = get_object_or_404(TipoInsumo, id=tp_insumo_id)

        if request.method == 'POST':

            nombre = request.POST.get('nombre_tipo_insumo')

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del tipo de insumo es requerido.')
                   
                    return redirect('editar_tipo_insumo', tp_insumo_id=tp_insumo_id)

                tp_insumo.nombre=nombre
                tp_insumo.usuario=request.user
                tp_insumo.actualizado_en = timezone.now()

                tp_insumo.save()

                messages.success(request, f'El tipo de insumo "{nombre}" fue actualizada exitosamente.')

                return redirect('gestionar_tipos_insumo')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre del tipo de insumo no puede ser uno ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'inventarios/tipos_insumo/editar_tipo_insumo.html', {'tp_insumo': tp_insumo})

@login_required
@base_today_required
def eliminar_tipo_insumo(request, tp_insumo_id):
    try:

        tp_insumo = get_object_or_404(TipoInsumo, id=tp_insumo_id)

        tp_insumo.delete()

        messages.success(request, f'El tipo de insumo "{tp_insumo.nombre}" fue eliminado exitosamente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return redirect('gestionar_tipos_insumo')

# **INSUMOS
@login_required
@base_today_required
def gestionar_insumos(request):
    try:
        query = request.GET.get("q", "")
        tp_insumo = request.GET.get("tpi", "")

        insumos = Insumo.objects.all()

        if query:
            insumos = insumos.filter(nombre__icontains=query)

        if tp_insumo:
            insumos = insumos.filter(tipo_id=tp_insumo)

        insumos = insumos.order_by("nombre")[:100]

        tp_insumos = TipoInsumo.objects.all()

    except Exception as e:
        return render(
            request,
            "errores/error_general.html",
            {"error_message": str(e)},
        )

    return render(
        request,
        "inventarios/insumos/gestionar_insumos.html",
        {
            "insumos": insumos,
            "query": query,
            "tp_insumos": tp_insumos,
            "tp_insumo": tp_insumo,
        },
    )

@login_required
@base_today_required
def agregar_insumo(request):
    try:

        if request.method == 'POST':

            nombre = request.POST.get('nombre_insumo')
            tipo_id = request.POST.get('tipo_insumo')
            unid_medida_id = request.POST.get('unid_medida')
            stock = decimal_normalizer.replace_comma(
                request.POST.get('stock_insumo')
            )
            precio_compra = decimal_normalizer.replace_comma(
                request.POST.get('precio_compra')
            )
            precio_venta = decimal_normalizer.replace_comma(
                request.POST.get('precio_venta')
            )
            stock_min = decimal_normalizer.replace_comma(
                request.POST.get('stock_min')
            )

            try:

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del insumo es requerido.')
                   
                    return redirect('agregar_insumo')

                if not tipo_id or not tipo_id.strip():
                
                    messages.warning(request, 'El tipo del insumo es requerido.')
                    
                    return redirect('agregar_insumo')

                if not unid_medida_id or not unid_medida_id.strip():
                
                    messages.warning(request, 'La unidad de medida del insumo es requerida.')
                    
                    return redirect('agregar_insumo')

                if not stock or stock < 0:
                
                    messages.warning(request, 'El valor stock del insumo es invalido.')
                    
                    return redirect('agregar_insumo')

                if not precio_compra or precio_compra < 0 or not precio_venta or precio_venta < 0:
                                
                    messages.warning(request, 'El valor de precio venta y precio compra del insumo no son validos.')
                                    
                    return redirect('agregar_insumo')

                if not stock_min or stock_min < 0:
                                
                    messages.warning(request, 'El valor del stock minimo del insumo es invalido.')
                    
                    return redirect('agregar_insumo')

                tipo = TipoInsumo.objects.get(id=tipo_id)

                unid_medida = UnidadMedida.objects.get(id=unid_medida_id)

                insumo = Insumo(
                    nombre=nombre,
                    tipo=tipo,
                    unidad_medida=unid_medida,
                    stock=stock,
                    precio_compra=precio_compra,
                    precio_venta=precio_venta,
                    stock_min=stock_min,
                    usuario=request.user
                )

                insumo.save()

                messages.success(request, f'El insumo "{nombre}" fue agregado exitosamente.')

                return redirect('gestionar_insumos')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre del insumo no puede ser uno ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    tipos_insumo = TipoInsumo.objects.all()
    unidades_medida = UnidadMedida.objects.all()

    return render(request, 'inventarios/insumos/agregar_insumo.html', {
        'tipos_insumo': tipos_insumo,
        'unidades_medida': unidades_medida
    })

@login_required
@base_today_required
def editar_insumo(request, insumo_id):
    try:

        insumo = get_object_or_404(Insumo, id=insumo_id)

        if request.method == 'POST':

            try:

                nombre = request.POST.get('nombre_insumo')
                tipo_id = request.POST.get('tipo_insumo')
                unid_medida_id = request.POST.get('unid_medida')
                precio_compra = decimal_normalizer.replace_comma(
                    request.POST.get('precio_compra')
                )
                precio_venta = decimal_normalizer.replace_comma(
                    request.POST.get('precio_venta')
                )
                stock_min = decimal_normalizer.replace_comma(
                    request.POST.get('stock_min')
                )

                precio_compra = Decimal(precio_compra)
                precio_venta = Decimal(precio_venta)

                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del insumo es requerido.')
                   
                    return redirect('editar_insumo', insumo_id=insumo_id)

                if not tipo_id or not tipo_id.strip():
                
                    messages.warning(request, 'El tipo del insumo es requerido.')
                    
                    return redirect('editar_insumo', insumo_id=insumo_id)


                if not unid_medida_id or not unid_medida_id.strip():
                
                    messages.warning(request, 'La unidad de medida del insumo es requerida.')
                    
                    return redirect('editar_insumo', insumo_id=insumo_id)

                if not precio_compra or precio_compra < 0 or not precio_venta or precio_venta < 0:
                                                
                    messages.warning(request, 'El valor de precio venta y precio compra del insumo no son validos.')

                    return redirect('editar_insumo', insumo_id=insumo_id)

                if not stock_min or stock_min < 0:
                                                                
                    messages.warning(request, 'El valor del stock minimo no es valido.')

                    return redirect('editar_insumo', insumo_id=insumo_id)

                tipo = TipoInsumo.objects.get(id=tipo_id)
                unid_medida = UnidadMedida.objects.get(id=unid_medida_id)

                insumo.nombre=nombre
                insumo.tipo=tipo
                insumo.unidad_medida=unid_medida
                insumo.precio_compra=precio_compra
                insumo.precio_venta=precio_venta
                insumo.stock_min=stock_min
                insumo.actualizado_en = timezone.now()
                insumo.usuario=request.user

                insumo.save()

                messages.success(request, f'El insumo "{nombre}" fue actualizado exitosamente.')

                return redirect('gestionar_insumos')
            
            except IntegrityError:

                messages.warning(request, f'Error: El nombre del insumo no puede ser uno ya existente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    tipos_insumo = TipoInsumo.objects.all()
    unidades_medida = UnidadMedida.objects.all()

    return render(request, 'inventarios/insumos/editar_insumo.html', {
        'insumo':insumo,
        'tipos_insumo': tipos_insumo,
        'unidades_medida': unidades_medida
    })

@login_required
@base_today_required
def eliminar_insumo(request, insumo_id):
    try:

        insumo = get_object_or_404(Insumo, id=insumo_id)

        insumo.delete()

        messages.success(request, f'El insumo "{insumo.nombre}" fue eliminado exitosamente.')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return redirect('gestionar_insumos')

# **MOVIMIENTOS INVENTARIO
@login_required
@base_today_required
def gestionar_movimientos(request):
    try:
        query = request.GET.get("q", "")

        fecha_inicio = request.GET.get("fecha_inicio")
        fecha_fin = request.GET.get("fecha_fin")

        insumos = Insumo.objects.all()

        if fecha_inicio and fecha_fin:
            query_date_config = {
                "start": fecha_inicio,
                "end": fecha_fin,
                "data": insumos
            }

            insumos = get_records_in_date_range(query_date_config)

        if query:
            insumos = insumos.filter(nombre__icontains=query)

        # Valor total del stock según el precio de venta
        insumos = insumos.annotate(
            valor_total_stock=ExpressionWrapper(
                F("stock") * F("precio_venta"),
                output_field=DecimalField(
                    max_digits=20,
                    decimal_places=1
                )
            )
        )

        insumos = insumos.order_by("nombre")[:200]

    except Exception as e:
        return render(
            request,
            "errores/error_general.html",
            {"error_message": str(e)},
        )

    return render(
        request,
        "inventarios/movimientos/gestionar_movimientos.html",
        {
            "insumos": insumos,
            "query": query,
        },
    )

@login_required
@base_today_required
@transaction.atomic
def registrar_movimiento(request):
    try:

        if request.method == 'POST':

            insumo_id = request.POST.get("insumo")
            tipo = request.POST.get("tipo")
            cantidad = request.POST.get("cantidad")
            observacion = request.POST.get("observacion", "")

            try:

                insumo = Insumo.objects.select_for_update().get(pk=insumo_id)

            except Insumo.DoesNotExist:

                messages.warning(request, 'El insumo no existe.')
                                
                return redirect('gestionar_movimientos')

            if tipo not in (
                MovimientoInsumo.ENTRADA,
                MovimientoInsumo.SALIDA,
            ):
                
                messages.warning(request, 'Tipo de movimeinto invalido.')
                                            
                return redirect('gestionar_movimientos')

            try:
                cantidad = Decimal(cantidad.replace(',', '.'))

            except (InvalidOperation, TypeError, AttributeError):

                messages.warning(request, 'Cantidad no válida.')

                return redirect('gestionar_movimientos')

            if cantidad <= 0:

                messages.warning(request, 'Cantidad debe ser mayor a 0.')
                                                                    
                return redirect('gestionar_movimientos')

            if tipo == MovimientoInsumo.SALIDA:
                
                if cantidad > insumo.stock:

                    messages.warning(request, f'No hay suficiente cantidad disponible: {str(insumo.stock)}')
                                                                                    
                    return redirect('gestionar_movimientos')
                
                insumo.stock -= cantidad
                insumo.actualizado_en = timezone.now()

            elif tipo == MovimientoInsumo.ENTRADA:

                insumo.stock += cantidad
                insumo.actualizado_en = timezone.now()

            insumo.save(update_fields=["stock", "actualizado_en"])

            movimiento = MovimientoInsumo.objects.create(
                insumo=insumo,
                tipo=tipo,
                cantidad=cantidad,
                observacion=observacion,
                usuario=request.user if request.user.is_authenticated else None,
                creado_en=timezone.now()
            )

            messages.success(request, f'La cantidad del insumo "{insumo.nombre}" ha sido actualizada con exito')

            return redirect('gestionar_movimientos')

    except Exception as e:
            return render(request, 'errores/error_general.html', {'error_message': str(e)})

@login_required
@base_today_required
def ver_movimiento(request, movimiento_id):
    try:
        insumo = get_object_or_404(Insumo, id=movimiento_id)

        fecha_inicio = request.GET.get('fecha_inicio')
        fecha_fin = request.GET.get('fecha_fin')

        if fecha_inicio and fecha_fin:

            query_date_config = {
                'start': fecha_inicio,
                'end': fecha_fin,
                'data': insumo.movimientos.all().order_by("-creado_en")
            }

            movimientos = get_records_in_date_range(query_date_config)

        else:
            
            movimientos = insumo.movimientos.all().order_by("-creado_en")[:100]

        return render(
            request,
            "inventarios/movimientos/ver_movimiento.html",
            {
                "insumo": insumo,
                "movimientos": movimientos,
            }
        )

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

# ?? Finalizados
# **=======================
# **PRODUCTOS
# **=======================
@login_required
@base_today_required
def gestion_productos(request):
    try:
        if request.method == 'GET':
            pass

    except Exception as e:
    
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'gestion_productos/principal.html')

@login_required
@base_today_required
def gestionar_productos(request):
    try:

        if request.method == 'GET':

            query = request.GET.get('q', '')
            grupo_id = request.GET.get('grupo', '')

            productos = Producto.objects.all()

            productos = Producto.objects.annotate(
                costo_produccion=ExpressionWrapper(
                    F("costo_adquisicion") + F("costo_mantenimiento"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            )

            if query:
                productos = productos.filter(nombre_producto__icontains=query)
                
            if grupo_id:
                productos = productos.filter(grupo_id=grupo_id)

            productos = productos.order_by('nombre_producto')[:100]

            grupos = Grupo.objects.all()

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'gestion_productos/productos/gestionar_productos.html', {
            'productos': productos,
            'query': query,
            'grupos': grupos,
            'grupo_id': grupo_id
    })
        
@login_required
@base_today_required
def agregar_producto(request):
    try:

        if request.method == 'POST':

            nombre = request.POST.get('nombre_producto')
            grupo_id = request.POST.get('grupo_producto')
            descripcion = request.POST.get('descripcion_producto')
            costo_adquisicion = request.POST.get('costo_produccion')
            precio_relativo_venta = request.POST.get('precio_r_venta')
            precio_venta = request.POST.get('precio_venta')
            costo_mantenimiento = request.POST.get('costo_mantenimiento')
            margen_utilidad = request.POST.get('margen_utilidad')
            imagen_producto = request.FILES.get("imagen_producto")

            insumos_asociados = request.POST.get(
                'insumos_asociados',
                '[]'
            )

            try:

                if not nombre or not nombre.strip():
                    raise ValueError(
                        'El nombre del producto es requerido.'
                    )

                if not grupo_id:
                    raise ValueError(
                        'Debe asignar un grupo al producto.'
                    )

                if (
                    not costo_adquisicion
                    or not costo_adquisicion.strip()
                    or Decimal(costo_adquisicion) < 0
                ):
                    raise ValueError(
                        'El valor del costo de adquisición no es valido.'
                    )

                if (
                    not precio_relativo_venta
                    or not precio_relativo_venta.strip()
                    or Decimal(precio_relativo_venta) < 0
                ):
                    raise ValueError(
                        'El valor del costo de adquisición no es valido.'
                    )

                if (
                    not precio_venta
                    or not precio_venta.strip()
                    or Decimal(precio_venta) < 0
                ):
                    raise ValueError(
                        'El precio del producto no es valido.'
                    )

                if (
                    not costo_mantenimiento
                    or not costo_mantenimiento.strip()
                    or Decimal(costo_mantenimiento) < 0
                ):
                    raise ValueError(
                        'El valor del costo de adquisición no es valido.'
                    )

                if (
                    not margen_utilidad
                    or not margen_utilidad.strip()
                    or Decimal(margen_utilidad) < 0
                ):
                    raise ValueError(
                        'El valor del costo de adquisición no es valido.'
                    )


                try:
                    insumos_asociados = json.loads(insumos_asociados)
                except json.JSONDecodeError:
                    raise ValueError(
                        'El formato de los insumos asociados no es válido.'
                    )

                if not isinstance(insumos_asociados, list):
                    raise ValueError(
                        'Los insumos asociados deben ser una lista.'
                    )

                grupo = Grupo.objects.get(id=grupo_id)

                with transaction.atomic():

                    producto = Producto(
                        nombre_producto=nombre,
                        grupo=grupo,
                        descripcion=descripcion,
                        costo_adquisicion=costo_adquisicion,
                        precio_relativo_venta=precio_relativo_venta,
                        precio_venta=precio_venta,
                        costo_mantenimiento=costo_mantenimiento,
                        margen_utilidad=margen_utilidad,
                        imagen_producto=(
                            imagen_producto
                            if imagen_producto
                            else "productos/logo.png"
                        ),
                        usuario=request.user
                    )

                    producto.full_clean()
                    producto.save()


                    for item in insumos_asociados:

                        id_insumo = item.get('id_insumo')
                        cantidad = item.get('cantidad')

                        if not id_insumo:
                            raise ValueError(
                                'Cada insumo debe tener un id_insumo.'
                            )

                        if cantidad is None:
                            raise ValueError(
                                f'El insumo {id_insumo} debe tener una cantidad.'
                            )

                        cantidad = Decimal(str(cantidad))

                        if cantidad <= 0:
                            raise ValueError(
                                f'La cantidad del insumo {id_insumo} '
                                'debe ser mayor a cero.'
                            )

                        try:
                            insumo = Insumo.objects.get(id=id_insumo)
                        except Insumo.DoesNotExist:
                            raise ValueError(
                                f'El insumo con ID {id_insumo} no existe.'
                            )

                        ProductoInsumo.objects.create(
                            producto=producto,
                            insumo=insumo,
                            cantidad=cantidad
                        )

                messages.success(
                    request,
                    f'Producto "{nombre}" agregado exitosamente.'
                )

                return redirect('gestionar_productos')

            except (ValueError, TypeError) as e:

                messages.error(
                    request,
                    f'Error: {str(e)}'
                )

                return redirect('agregar_producto')

        grupos = Grupo.objects.all()
        insumos = Insumo.objects.all()
        tp_insumos = TipoInsumo.objects.all()

        return render(
            request,
            'gestion_productos/productos/agregar_producto.html',
            {
                'grupos': grupos,
                'insumos': insumos,
                'tp_insumos': tp_insumos
            }
        )

    except Exception as e:

        return render(
            request,
            'errores/error_general.html',
            {
                'error_message': str(e)
            }
        )

@login_required
@base_today_required
def editar_producto(request, producto_id):
    try:
        producto = get_object_or_404(
            Producto,
            id=producto_id
        )

        if request.method == 'POST':

            nombre = request.POST.get('nombre_producto').upper()
            grupo_id = request.POST.get('grupo_producto')
            descripcion = request.POST.get('descripcion_producto').upper()
            costo_adquisicion = request.POST.get('costo_produccion')
            precio_relativo_venta = request.POST.get('precio_r_venta')
            precio_venta = request.POST.get('precio_venta')
            costo_mantenimiento = request.POST.get('costo_mantenimiento')
            margen_utilidad = request.POST.get('margen_utilidad')
            imagen_producto = request.FILES.get('imagen_producto')

            insumos_asociados = request.POST.get(
                'insumos_asociados',
                '[]'
            )

            try:

                # **==============================
                # VALIDACIONES
                # **==============================

                if not nombre or not nombre.strip():
                    raise ValueError(
                        'El nombre del producto es requerido.'
                    )

                if not grupo_id:
                    raise ValueError(
                        'Debe asignar un grupo al producto.'
                    )

                if (
                    not costo_adquisicion
                    or not costo_adquisicion.strip()
                    or Decimal(costo_adquisicion) < 0
                ):
                    raise ValueError(
                        'El valor del costo de adquisición no es válido.'
                    )

                if (
                    not precio_relativo_venta
                    or not precio_relativo_venta.strip()
                    or Decimal(precio_relativo_venta) < 0
                ):
                    raise ValueError(
                        'El valor del precio relativo de venta no es válido.'
                    )

                if (
                    not precio_venta
                    or not precio_venta.strip()
                    or Decimal(precio_venta) < 0
                ):
                    raise ValueError(
                        'El precio del producto no es válido.'
                    )

                if (
                    not costo_mantenimiento
                    or not costo_mantenimiento.strip()
                    or Decimal(costo_mantenimiento) < 0
                ):
                    raise ValueError(
                        'El valor del costo de mantenimiento no es válido.'
                    )

                if (
                    not margen_utilidad
                    or not margen_utilidad.strip()
                    or Decimal(margen_utilidad) < 0
                ):
                    raise ValueError(
                        'El margen de utilidad no es válido.'
                    )

                # **==============================
                # PROCESAR INSUMOS
                # **==============================

                try:
                    insumos_asociados = json.loads(insumos_asociados)
                except json.JSONDecodeError:
                    raise ValueError(
                        'El formato de los insumos asociados no es válido.'
                    )

                if not isinstance(insumos_asociados, list):
                    raise ValueError(
                        'Los insumos asociados deben ser una lista.'
                    )

                grupo = Grupo.objects.get(id=grupo_id)

                # **==============================
                # ACTUALIZACIÓN
                # **==============================

                with transaction.atomic():

                    producto.nombre_producto = nombre.strip()
                    producto.grupo = grupo
                    producto.descripcion = descripcion

                    producto.costo_adquisicion = costo_adquisicion
                    producto.precio_relativo_venta = precio_relativo_venta
                    producto.precio_venta = precio_venta
                    producto.costo_mantenimiento = costo_mantenimiento
                    producto.margen_utilidad = margen_utilidad

                    producto.actualizado_en = timezone.now()
                    producto.usuario=request.user

                    # Solo cambiar imagen si se recibió una nueva
                    if imagen_producto:
                        producto.imagen_producto = imagen_producto

                    producto.full_clean()
                    producto.save()

                    # --------------------------------
                    # Eliminar insumos anteriores
                    # --------------------------------

                    ProductoInsumo.objects.filter(
                        producto=producto
                    ).delete()

                    # --------------------------------
                    # Crear nuevamente los insumos
                    # --------------------------------

                    for item in insumos_asociados:

                        if not isinstance(item, dict):
                            raise ValueError(
                                'Cada insumo asociado debe ser un objeto válido.'
                            )

                        id_insumo = item.get('id_insumo')
                        cantidad = item.get('cantidad')

                        if not id_insumo:
                            raise ValueError(
                                'Cada insumo debe tener un id_insumo.'
                            )

                        if cantidad is None:
                            raise ValueError(
                                f'El insumo {id_insumo} debe tener una cantidad.'
                            )

                        try:
                            cantidad = Decimal(str(cantidad))
                        except (InvalidOperation, ValueError, TypeError):
                            raise ValueError(
                                f'La cantidad del insumo {id_insumo} no es válida.'
                            )

                        if cantidad <= 0:
                            raise ValueError(
                                f'La cantidad del insumo {id_insumo} '
                                'debe ser mayor a cero.'
                            )

                        try:
                            insumo = Insumo.objects.get(
                                id=id_insumo
                            )
                        except Insumo.DoesNotExist:
                            raise ValueError(
                                f'El insumo con ID {id_insumo} no existe.'
                            )

                        ProductoInsumo.objects.create(
                            producto=producto,
                            insumo=insumo,
                            cantidad=cantidad
                        )

                messages.success(
                    request,
                    f'Producto "{nombre}" actualizado exitosamente.'
                )

                return redirect('gestionar_productos')

            except (ValueError, TypeError, InvalidOperation) as e:

                messages.error(
                    request,
                    f'Error: {str(e)}'
                )

                return redirect(
                    'editar_producto',
                    producto_id=producto.id
                )

        # **======================================
        # DATOS PARA MOSTRAR EL FORMULARIO
        # **======================================

        grupos = Grupo.objects.all()
        insumos = Insumo.objects.all()
        tp_insumos = TipoInsumo.objects.all()

        # Insumos actualmente asociados al producto
        insumos_producto = ProductoInsumo.objects.filter(
            producto=producto
        ).select_related('insumo')

        return render(
            request,
            'gestion_productos/productos/editar_producto.html',
            {
                'producto': producto,
                'grupos': grupos,
                'insumos': insumos,
                'tp_insumos': tp_insumos,
                'insumos_producto': insumos_producto
            }
        )

    except Producto.DoesNotExist:
        messages.error(
            request,
            'El producto solicitado no existe.'
        )

        return redirect('gestionar_productos')

    except Exception as e:

        return render(
            request,
            'errores/error_general.html',
            {
                'error_message': str(e)
            }
        )

@login_required
@base_today_required
def eliminar_producto(request, producto_id):
    try:
        producto = get_object_or_404(Producto, id=producto_id)
        producto.delete()
        messages.success(request, f'Producto "{producto.nombre_producto}" eliminado exitosamente.')
    except Exception as e:
        messages.error(request, f'Error: {e}')
    return redirect('gestionar_productos')

# ?? Finalizados
# **=======================
# **PEDIDOS
# **=======================
@login_required
@base_today_required
def gestionar_pedidos(request):
    try:
        with connection.cursor() as cursor:
            columnas_pedido = {
                columna.name
                for columna in connection.introspection.get_table_description(
                    cursor, Pedido._meta.db_table
                )
            }

        if "activo" in columnas_pedido:
            pedidos = Pedido.objects.filter(activo=True).order_by('-numero_pedido')
        else:
            pedidos = Pedido.objects.defer("activo").order_by('-numero_pedido')
            messages.warning(
                request,
                "La base de datos no tiene la columna 'activo'. Ejecute las "
                "migraciones para habilitar la desactivación; se muestran todos "
                "los pedidos temporalmente.",
            )
        query = request.GET.get('q', '')
        fecha_inicio = request.GET.get('fecha_inicio')
        fecha_fin = request.GET.get('fecha_fin')
        medio_pago = request.GET.get('medio_pago')

        if query:
            pedidos = pedidos.filter(numero_pedido__icontains=query)

        if fecha_inicio and fecha_fin:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d')
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d') + timedelta(days=1) - timedelta(seconds=1)
            pedidos = pedidos.filter(creado_en__range=[fecha_inicio_dt, fecha_fin_dt])

        if medio_pago in ['2', '3', '4', '5']:
            pedidos = pedidos.filter(estado_pedido=medio_pago)

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'pedidos/gestionar_pedidos.html', {'pedidos': pedidos,})
    
@login_required
@base_today_required
def agregar_pedido(request, numero_mesa=None):
    try:
        if request.method == 'POST':
            # ?==================================
            # ? VALIDACION GENERAL
            # ?==================================
            raw_json = request.POST.get("datos-pedido", "").strip()
            if not raw_json:
                messages.warning(request, "No se recibieron los datos de la comanda.")
                return redirect(request.path)

            try:
                datos_pedido = json.loads(raw_json)
            except json.JSONDecodeError:
                messages.warning(request, "El formato de los datos del pedido no es válido.")
                return redirect(request.path)

            # ?==================================
            # ? EXTRACCION Y VALIDACION DE DATOS
            # ?==================================
            num_pedido = datos_pedido.get("numero_pedido")
            num_mesa_o_barra = datos_pedido.get("numero_mesa")
            es_barra = datos_pedido.get("es_barra")
            nuevos_productos = datos_pedido.get("productos") or []
            estado_cuenta = datos_pedido.get("estado_cuenta")  # COMANDAR = 1 / COBRAR = 0
            num_medio_pago = datos_pedido.get("medio_pago")

            # Si no se comanda al menos un producto
            if not isinstance(nuevos_productos, list) or len(nuevos_productos) < 1:
                messages.warning(request, "Debes agregar al menos 1 producto al pedido para continuar.")
                return redirect(request.path)

            # Si el estado de la cuenta no esta en el rango permitido
            try:
                estado_mesa_val = int(estado_cuenta)
            except (TypeError, ValueError):
                messages.error(request, "El estado de la cuenta no es válido.")
                return redirect(request.path)

            if estado_mesa_val not in (0, 1):
                messages.error(request, "Estado de cuenta no soportado.")
                return redirect(request.path)

            # Si el medio de pago no es un numero valido
            estado_pedido_val = 1
            if num_medio_pago not in (None, ""):
                try:
                    estado_pedido_val = int(num_medio_pago)
                except (TypeError, ValueError):
                    messages.error(request, "El medio de pago no es válido.")
                    return redirect(request.path)

            # Cobro directo sin comandar: exige medio de pago entre 2 y 5 antes de tocar stock
            if estado_mesa_val == 0 and estado_pedido_val not in MEDIOS_PAGO_COBRO:
                messages.warning(
                    request,
                    "Para cobrar directamente debes seleccionar un medio de pago válido.",
                )
                return redirect(request.path)

            # Si el pedido no existe o esta ocupado
            mesa = pedidos_utils.mesa_manager.get_instance(
                model=Mesa,
                mesa_id=num_mesa_o_barra,
                es_barra=es_barra,
                fallback_numero_mesa=numero_mesa,
                strict=True,
            )

            es_num_pedido_ocupado = pedidos_utils.pedido_associate.validate(
                model_mesa=Mesa,
                numero_pedido=num_pedido,
                es_barra=es_barra,
                mesa_actual_pk=mesa.pk,
                excluir_mesa_actual=True,
            )

            if not es_num_pedido_ocupado["valido"]:
                messages.error(request, es_num_pedido_ocupado["error"])
                return redirect("barra")

            pedido_val = es_num_pedido_ocupado["numero_pedido"]

            # ?==================================
            # ? CALCULO DE TOTAL Y PRODUCTOS
            # ?==================================
            productos_a_crear = []
            total_calculado = 0

            for item in nuevos_productos:
                prod_id = item.get("id")
                cantidad_raw = item.get("cantidad")

                try:
                    cantidad = int(cantidad_raw)
                except (TypeError, ValueError):
                    messages.error(request, "La cantidad de un producto no es válida.")
                    return redirect(request.path)

                if cantidad < 1:
                    messages.error(request, "Cada producto debe tener cantidad mínima de 1.")
                    return redirect(request.path)

                producto = Producto.objects.filter(pk=prod_id).first()
                if producto is None:
                    messages.error(request, f"El producto con ID {prod_id} no existe.")
                    return redirect(request.path)

                precio_unitario = getattr(producto, "precio_venta", 0) or 0
                total_calculado += int(precio_unitario) * cantidad
                productos_a_crear.append((producto, cantidad))

            # ?==================================
            # ? VALIDACION Y DESCUENTO DE INSUMOS
            # ?==================================
            requerimientos_insumo = {}

            for producto, cantidad_prod in productos_a_crear:
                receta = ProductoInsumo.objects.select_related("insumo").filter(producto=producto)

                if not receta.exists():
                    messages.error(
                        request,
                        f'No se puede registrar el pedido: el producto "{producto.nombre_producto}" no tiene insumos configurados.',
                    )
                    return redirect(request.path)

                cantidad_prod_dec = Decimal(str(cantidad_prod))

                for detalle in receta:
                    cantidad_requerida = cantidad_prod_dec * detalle.cantidad
                    insumo_id = detalle.insumo.pk

                    if insumo_id not in requerimientos_insumo:
                        requerimientos_insumo[insumo_id] = {
                            "insumo_base": detalle.insumo,
                            "requerido": Decimal("0.0"),
                            "productos": set(),
                        }

                    requerimientos_insumo[insumo_id]["requerido"] += cantidad_requerida
                    requerimientos_insumo[insumo_id]["productos"].add(producto.nombre_producto)

            # ?==================================
            # ? CREAR PEDIDO Y ACTUALIZAR MESA
            # ?==================================
            try:
                with transaction.atomic():
                    insumos_bloqueados = {
                        insumo.pk: insumo
                        for insumo in Insumo.objects.select_for_update().filter(pk__in=requerimientos_insumo.keys())
                    }

                    insumos_sin_stock = []

                    for insumo_id, info in requerimientos_insumo.items():
                        insumo = insumos_bloqueados.get(insumo_id)
                        cantidad_requerida = info["requerido"]

                        if not insumo or cantidad_requerida > insumo.stock:
                            stock_disponible = insumo.stock if insumo else Decimal("0.0")
                            nombre_insumo = insumo.nombre if insumo else info["insumo_base"].nombre
                            productos_afectados = ", ".join(sorted(info["productos"]))
                            insumos_sin_stock.append(
                                f'"{nombre_insumo}" (requerido: {cantidad_requerida}, disponible: {stock_disponible}, producto: {productos_afectados})'
                            )

                    if insumos_sin_stock:
                        messages.error(
                            request,
                            "No se puede registrar el pedido por falta de stock en el insumo: "
                            + "; ".join(insumos_sin_stock),
                        )
                        return redirect(request.path)

                    TODAY_NOW_LOCAL = timezone.now()
                    for insumo_id, info in requerimientos_insumo.items():
                        insumo = insumos_bloqueados[insumo_id]
                        insumo.stock -= info["requerido"]
                        insumo.actualizado_en = TODAY_NOW_LOCAL
                        insumo.save(update_fields=["stock", "actualizado_en"])

                    datos_pedido_crear = {
                        "mesa": mesa,
                        "total_pedido": total_calculado,
                        "estado_pedido": estado_pedido_val if estado_mesa_val == 0 else 1,
                        "usuario": request.user if request.user.is_authenticated else None,
                        "actualizado_en": TODAY_NOW_LOCAL,
                    }

                    if pedido_val and not Pedido.objects.filter(pk=pedido_val).exists():
                        datos_pedido_crear["numero_pedido"] = pedido_val

                    pedido = Pedido.objects.create(**datos_pedido_crear)

                    for producto, cantidad in productos_a_crear:
                        PedidoProducto.objects.create(
                            pedido=pedido,
                            producto=producto,
                            cantidad=cantidad,
                        )

                    mesa = pedidos_utils.update_estado_mesa.switch(
                        mesa=mesa,
                        estado_cuenta=estado_mesa_val,
                        numero_pedido=pedido.numero_pedido,
                        usuario=request.user,
                    )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect(request.path)

            # ?==================================
            # ? IMPRESION POS Y REDIRECCION
            # ?==================================
            es_comanda = estado_mesa_val == 1

            if es_comanda:
                _emitir_y_notificar_ticket_pedido(
                    request,
                    pedido=pedido,
                    productos=productos_a_crear,
                    mesa=mesa,
                    is_comanda=True,
                    accion_ok="comandado e impreso",
                    accion_skip="comandado (impresión de comandas desactivada)",
                    accion_error="comandado, pero no se pudo imprimir",
                    created_at=TODAY_NOW_LOCAL,
                )
                return redirect("editar_pedido", numero_pedido=pedido.numero_pedido)

            _emitir_y_notificar_ticket_pedido(
                request,
                pedido=pedido,
                productos=productos_a_crear,
                mesa=mesa,
                is_comanda=False,
                accion_ok="cobrado y cuenta impresa",
                accion_skip="cobrado (impresión de cuentas desactivada)",
                accion_error="cobrado, pero no se pudo imprimir la cuenta",
                created_at=TODAY_NOW_LOCAL,
            )
            return redirect("barra")

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    # ?=========================================
    # ? CARGAR DATOS PARA PLANTILLA
    # ?=========================================
    grupos = Grupo.objects.all().order_by('nombre_grupo')
    productos = Producto.objects.all().order_by('nombre_producto')
    ultimo_pedido = Pedido.objects.order_by('numero_pedido').last()
    siguiente_numero_pedido = ultimo_pedido.numero_pedido + 1 if ultimo_pedido else 1

    return render(request, 'pedidos/agregar_pedido.html', {
        'grupos': grupos,
        'productos': productos,
        'mesa_seleccionada': numero_mesa,
        'es_barra': numero_mesa in [100, 101, 102, 103, 104, 105],
        'numero_barra': numero_mesa - 99 if numero_mesa in [100, 101, 102, 103, 104, 105] else None,
        'siguiente_numero_pedido': siguiente_numero_pedido,
    })

@login_required
@base_today_required
def ver_pedido(request, numero_pedido):
    try:
        pedido = Pedido.objects.get(numero_pedido=numero_pedido)
        productos_con_cantidades = []

        detalles = PedidoProducto.objects.filter(pedido=pedido).select_related("producto")
        for detalle in detalles:
            producto = detalle.producto
            cantidad = int(detalle.cantidad or 0)
            precio_unitario_sin_decimales = pedidos_utils.clean_decimals(
                getattr(producto, "precio_venta", 0)
            )
            total_producto = int(precio_unitario_sin_decimales * cantidad)

            productos_con_cantidades.append({
                "producto": producto,
                "cantidad": cantidad,
                "precio_unitario": precio_unitario_sin_decimales,
                "total_producto": total_producto,
            })

    except Exception as e:
        return render(request, "errores/error_general.html", {"error_message": str(e)})

    return render(request, "pedidos/ver_pedido.html", {
        "pedido": pedido,
        "productos_con_cantidades": productos_con_cantidades,
    })

@login_required
@base_today_required
def editar_pedido(request, numero_pedido):
    pedido = get_object_or_404(
        Pedido.objects.select_related("mesa", "usuario"),
        numero_pedido=numero_pedido,
    )

    try:
        if request.method == "POST":
            # ==================================
            # 1. VALIDACION GENERAL DEL JSON
            # ==================================
            raw_json = request.POST.get("datos-pedido", "").strip()
            if not raw_json:
                messages.warning(request, "No se recibieron los datos de la comanda.")
                return redirect(request.path)

            try:
                datos_pedido = json.loads(raw_json)
            except json.JSONDecodeError:
                messages.warning(request, "El formato de los datos del pedido no es válido.")
                return redirect(request.path)

            nuevos_productos = datos_pedido.get("productos") or []
            estado_cuenta = datos_pedido.get("estado_cuenta")  # COMANDAR = 1 / COBRAR = 0
            num_medio_pago = datos_pedido.get("medio_pago")

            if not isinstance(nuevos_productos, list) or len(nuevos_productos) < 1:
                messages.warning(request, "El pedido debe tener al menos 1 producto.")
                return redirect(request.path)

            try:
                estado_mesa_val = int(estado_cuenta)
            except (TypeError, ValueError):
                messages.error(request, "El estado de la cuenta no es válido.")
                return redirect(request.path)

            if estado_mesa_val not in (0, 1):
                messages.error(request, "Estado de cuenta no soportado.")
                return redirect(request.path)

            estado_pedido_val = pedido.estado_pedido
            if num_medio_pago not in (None, ""):
                try:
                    estado_pedido_val = int(num_medio_pago)
                except (TypeError, ValueError):
                    messages.error(request, "El medio de pago no es válido.")
                    return redirect(request.path)

            # ==================================
            # 2. AGRUPAR CANTIDADES NUEVAS Y CALCULAR TOTAL
            # ==================================
            cantidades_nuevas = {}  # {producto_id: cantidad_int}
            productos_map = {}    # {producto_id: instancia Producto}
            total_calculado = 0

            for item in nuevos_productos:
                prod_id_raw = item.get("id")
                cantidad_raw = item.get("cantidad")

                try:
                    prod_id = int(prod_id_raw)
                    cantidad = int(cantidad_raw)
                except (TypeError, ValueError):
                    messages.error(request, "ID o cantidad de producto no válidos.")
                    return redirect(request.path)

                if cantidad < 1:
                    messages.error(request, "Cada producto debe tener cantidad mínima de 1.")
                    return redirect(request.path)

                producto = productos_map.get(prod_id)
                if producto is None:
                    producto = Producto.objects.filter(pk=prod_id).first()
                    if producto is None:
                        messages.error(request, f"El producto con ID {prod_id} no existe.")
                        return redirect(request.path)
                    productos_map[prod_id] = producto

                cantidades_nuevas[prod_id] = cantidades_nuevas.get(prod_id, 0) + cantidad

            for prod_id, cantidad in cantidades_nuevas.items():
                precio_unitario = getattr(productos_map[prod_id], "precio_venta", 0) or 0
                total_calculado += int(precio_unitario) * cantidad

            # ==================================
            # 3. CALCULAR DELTA DE INSUMOS (ANTERIOR VS NUEVO)
            # ==================================
            detalles_anteriores = list(
                PedidoProducto.objects.select_related("producto").filter(pedido=pedido)
            )
            cantidades_anteriores = {}
            for det in detalles_anteriores:
                cantidades_anteriores[det.producto_id] = (
                    cantidades_anteriores.get(det.producto_id, 0) + det.cantidad
                )
                if det.producto_id not in productos_map:
                    productos_map[det.producto_id] = det.producto

            # delta_insumo > 0 => descontar stock adicional
            # delta_insumo < 0 => devolver stock al insumo
            delta_insumos = {}  # {insumo_id: {"insumo_base": Insumo, "delta": Decimal, "productos": set()}}

            def acumular_receta(producto, multiplicador_cantidad, signo):
                receta = ProductoInsumo.objects.select_related("insumo").filter(producto=producto)
                if signo > 0 and not receta.exists():
                    raise ValueError(
                        f'No se puede guardar el pedido: el producto "{producto.nombre_producto}" no tiene insumos configurados.'
                    )
                for detalle in receta:
                    ajuste = Decimal(str(multiplicador_cantidad)) * detalle.cantidad * signo
                    insumo_id = detalle.insumo.pk
                    if insumo_id not in delta_insumos:
                        delta_insumos[insumo_id] = {
                            "insumo_base": detalle.insumo,
                            "delta": Decimal("0.0"),
                            "productos": set(),
                        }
                    delta_insumos[insumo_id]["delta"] += ajuste
                    delta_insumos[insumo_id]["productos"].add(producto.nombre_producto)

            todos_prod_ids = set(cantidades_anteriores.keys()) | set(cantidades_nuevas.keys())
            for prod_id in todos_prod_ids:
                cant_ant = cantidades_anteriores.get(prod_id, 0)
                cant_nva = cantidades_nuevas.get(prod_id, 0)
                diff = cant_nva - cant_ant
                if diff != 0:
                    acumular_receta(productos_map[prod_id], abs(diff), 1 if diff > 0 else -1)

            # ==================================
            # 4. TRANSACCION ATOMICA: STOCK, DETALLES Y PEDIDO
            # ==================================
            with transaction.atomic():
                insumos_bloqueados = {
                    insumo.pk: insumo
                    for insumo in Insumo.objects.select_for_update().filter(pk__in=delta_insumos.keys())
                }

                insumos_sin_stock = []
                for insumo_id, info in delta_insumos.items():
                    delta = info["delta"]
                    if delta > 0:
                        insumo = insumos_bloqueados.get(insumo_id)
                        if not insumo or delta > insumo.stock:
                            stock_disp = insumo.stock if insumo else Decimal("0.0")
                            nombre_ins = insumo.nombre if insumo else info["insumo_base"].nombre
                            prods_str = ", ".join(sorted(info["productos"]))
                            insumos_sin_stock.append(
                                f'"{nombre_ins}" (requerido adicional: {delta}, disponible: {stock_disp}, producto: {prods_str})'
                            )

                if insumos_sin_stock:
                    messages.error(
                        request,
                        "No se pueden guardar los cambios por falta de stock en: "
                        + "; ".join(insumos_sin_stock),
                    )
                    return redirect(request.path)

                TODAY_NOW_LOCAL = timezone.now()
                for insumo_id, info in delta_insumos.items():
                    delta = info["delta"]
                    if delta != 0:
                        insumo = insumos_bloqueados[insumo_id]
                        insumo.stock -= delta  # Si delta es negativo, suma al stock
                        insumo.actualizado_en = TODAY_NOW_LOCAL
                        insumo.save(update_fields=["stock", "actualizado_en"])

                # Reemplazar detalles del pedido por el estado final validado
                PedidoProducto.objects.filter(pedido=pedido).delete()
                for prod_id, cantidad in cantidades_nuevas.items():
                    PedidoProducto.objects.create(
                        pedido=pedido,
                        producto=productos_map[prod_id],
                        cantidad=cantidad,
                    )

                pedido.total_pedido = total_calculado
                pedido.estado_pedido = estado_pedido_val if estado_mesa_val == 0 else 1
                pedido.actualizado_en = TODAY_NOW_LOCAL
                if request.user.is_authenticated:
                    pedido.usuario = request.user
                pedido.save(update_fields=["total_pedido", "estado_pedido", "actualizado_en", "usuario"])

                if pedido.mesa:
                    pedidos_utils.update_estado_mesa.switch(
                        mesa=pedido.mesa,
                        estado_cuenta=estado_mesa_val,
                        numero_pedido=pedido.numero_pedido,
                        usuario=request.user,
                    )

            # ==================================
            # 5. IMPRESION POS Y REDIRECCION
            # ==================================
            if estado_mesa_val == 1:
                # Solo productos/cantidades que aumentaron respecto al estado anterior
                productos_nuevos_comanda = []
                for prod_id, cant_nva in cantidades_nuevas.items():
                    cant_ant = cantidades_anteriores.get(prod_id, 0)
                    diff = cant_nva - cant_ant
                    if diff > 0:
                        productos_nuevos_comanda.append((productos_map[prod_id], diff))

                if productos_nuevos_comanda:
                    _emitir_y_notificar_ticket_pedido(
                        request,
                        pedido=pedido,
                        productos=productos_nuevos_comanda,
                        mesa=pedido.mesa,
                        is_comanda=True,
                        accion_ok="actualizado y comanda impresa",
                        accion_skip="actualizado (impresión de comandas desactivada)",
                        accion_error="actualizado, pero no se pudo imprimir la comanda",
                        created_at=TODAY_NOW_LOCAL,
                    )
                else:
                    messages.info(
                        request,
                        f"Pedido #{pedido.numero_pedido} actualizado (sin productos nuevos para comandar).",
                    )
                return redirect(request.path)

            # Cobrar / finalizar (estado_mesa_val == 0)
            if num_medio_pago not in [2, 3, 4, 5]:
                messages.warning(request, "Se requiere seleccionar un medio de pago para finalizar")
                return redirect(request.path)

            productos_finales = [
                (productos_map[prod_id], cantidad)
                for prod_id, cantidad in cantidades_nuevas.items()
            ]
            _emitir_y_notificar_ticket_pedido(
                request,
                pedido=pedido,
                productos=productos_finales,
                mesa=pedido.mesa,
                is_comanda=False,
                accion_ok="cobrado y cuenta impresa",
                accion_skip="cobrado (impresión de cuentas desactivada)",
                accion_error="cobrado, pero no se pudo imprimir la cuenta",
                created_at=TODAY_NOW_LOCAL,
            )
            return redirect("barra")

    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect(request.path)
    except Exception as e:
        return render(request, "errores/error_general.html", {"error_message": str(e)})

    # ==========================================
    # GET: PREPARAR DATOS PARA EDITAR_PEDIDO.HTML
    # ==========================================
    grupos = Grupo.objects.all().order_by("nombre_grupo")
    productos = Producto.objects.select_related("grupo").all().order_by("nombre_producto")
    medio_pago_actual_str = str(pedido.estado_pedido or "").strip()

    medios_pago_checked = {
        "ninguno": medio_pago_actual_str == "1",
        "efectivo": medio_pago_actual_str == "2",
        "nequi": medio_pago_actual_str == "3",
        "daviplata": medio_pago_actual_str == "4",
        "tarjeta": medio_pago_actual_str == "5",
    }

    detalles_actuales = (
        PedidoProducto.objects.select_related("producto")
        .filter(pedido=pedido)
        .order_by("id")
    )

    items_pedido_json = [
        {
            "id": det.producto.id,
            "nombre": det.producto.nombre_producto,
            "precio": int(det.producto.precio_venta or 0),
            "cantidad": det.cantidad,
        }
        for det in detalles_actuales
    ]

    numero_mesa = pedido.mesa.numero_mesa if pedido.mesa else None
    es_barra = numero_mesa in [100, 101, 102, 103, 104, 105]
    numero_barra = (numero_mesa - 99) if es_barra and numero_mesa is not None else None

    return render(
        request,
        "pedidos/editar_pedido.html",
        {
            "pedido": pedido,
            "grupos": grupos,
            "productos": productos,
            "mesa_seleccionada": numero_mesa,
            "es_barra": es_barra,
            "numero_barra": numero_barra,
            "medio_pago_actual": medio_pago_actual_str,
            "medios_pago_checked": medios_pago_checked,
            "items_pedido_json": items_pedido_json,
        },
    )

@login_required
@base_today_required
def eliminar_pedido(request, numero_pedido):
    try:
        pedido = get_object_or_404(Pedido, numero_pedido=numero_pedido)
        pedido.activo = False
        pedido.save(update_fields=['activo'])
        messages.success(request, f'Pedido #{numero_pedido} eliminado exitosamente')
    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    return redirect('gestionar_pedidos')

# **=======================
# **CONFIGURACION POS
# **=======================
@login_required
@base_today_required
@user_passes_test(is_user_or_staff, login_url="barra")
def configuracion_pos(request):
    config = ConfiguracionPOS.get_solo()

    if request.method == "POST":
        form = ConfiguracionPOSForm(request.POST, instance=config)
        if form.is_valid():
            config = form.save(commit=False)
            config.actualizado_en = timezone.localtime(timezone.now())
            config.actualizado_por = request.user
            config.save(
                update_fields=[
                    "imprimir_comandas",
                    "imprimir_cuentas",
                    "imprimir_retiros",
                    "imprimir_cierres",
                    "abrir_cajon_en_retiros",
                    "abrir_cajon_en_cierres",
                    "actualizado_en",
                    "actualizado_por",
                ]
            )
            messages.success(request, "Configuración de impresión POS actualizada.")
            return redirect("configuracion_pos")
        messages.warning(request, "Revisa los campos del formulario de configuración.")
    else:
        form = ConfiguracionPOSForm(instance=config)

    return render(
        request,
        "pos/configuracion_pos.html",
        {
            "form": form,
            "config": config,
        },
    )


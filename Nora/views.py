from django.contrib.auth.decorators import login_required
from django.contrib.auth import login as auth_login
from django.contrib import messages
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.timezone import  localtime, now, make_aware
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from .decorators import base_today_required
import json

from .models import Producto, Grupo, Mesa, Pedido, PedidoProducto, Base, Retiro, Cierre, UnidadMedida, TipoInsumo, Insumo, MovimientoInsumo

from .utils.login import auth_form
from .utils.pedidos import sum_total_pedidos_utils, percent_by_status_pedido_utils, total_by_status_pedido_utils
from .utils.arqueos import get_total_sum
from .utils.dates import query_date_range, validate_base_today, get_date_range
from .utils.validations import monto_observation_required

# =======================
# LOGIN
# =======================
# ** Finalizado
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

                if validate_base_today.verify(Base):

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

# =======================
# PRINCIPAL
# =======================
# !! Pendiente: Desarrollar funcionalidades para informe: - 3 Productos mas vendidos en el mes, - 3 Insumos proximos a agotarse, - dia de la semana con menor venta en el mes
@login_required
@base_today_required
def index(request):
    try:

        if request.method == 'GET':

            total_venta_del_dia = sum_total_pedidos_utils.calculate(
                Pedido, 
                "creado_en", 
                "total_pedido"
            )

            porcentajes_medio_pago = percent_by_status_pedido_utils.calculate(
                Pedido,
                "creado_en",
                "total_pedido",
                "estado_pedido",
                [2, 3, 4, 5]
            )

            totales_por_estado = total_by_status_pedido_utils.calculate(
                Pedido,
                "creado_en",
                "total_pedido",
                "estado_pedido",
                [2, 3, 4, 5]
            )

            context = {
                'total_pedidos_hoy': total_venta_del_dia,
                'porcentajes': porcentajes_medio_pago,
                'totales': totales_por_estado
            }
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'index/index.html', context)
    
# =======================
# BARRA
# =======================
# ** Finalizados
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

# =======================
# BASES
# =======================
# ** Finalizados
@login_required
@base_today_required
def gestionar_bases(request):
    try:

        if request.method == 'GET':

            fecha_inicio = request.GET.get('fecha_inicio')
            fecha_fin = request.GET.get('fecha_fin')

            if fecha_inicio and fecha_fin:

                query_date_config = {
                    'start': fecha_inicio,
                    'end': fecha_fin,
                    'data': Base.objects.all()
                }

                bases = query_date_range.calc(query_date_config)

            else:
                
                bases = Base.objects.all().order_by('-creado_en')[:100]

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render (request,'bases/gestionar_bases.html', {'bases': bases})
    
@login_required
def agregar_base(request):
    try:

        base_exists = validate_base_today.verify(Base)

        if request.method == 'POST':  

            monto = request.POST.get('base_dia')
            observacion = request.POST.get('base_observacion')

            if base_exists:

                messages.warning(request, 'Ya existe una base para el dia hoy')
                return redirect('index')
            
            else:
                try:

                    if monto_observation_required.verify(
                        monto, observacion, False, True
                    ):
                   
                        base = Base(
                            base_dia=monto,
                            base_observacion=observacion,
                            usuario=request.user
                        )

                        base.save()

                        messages.success(request, f'Bienvenido {request.user}')

                        return redirect('index')
                
                except (ValueError, TypeError) as e:
                    messages.error(request, f'Error: {str(e)}')
                    return redirect('agregar_base')
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'bases/agregar_base.html', {'existe_base': base_exists})

@login_required
@base_today_required
def editar_base(request, base_id):
    try:

        if request.method == 'POST':

            base = get_object_or_404(Base, id=base_id)

            monto = request.POST.get('base_dia')
            observacion = request.POST.get('base_observacion')

            try: 

                if monto_observation_required.verify(
                    monto, observacion
                ):
                
                    base.base_dia = monto
                    base.base_observacion = observacion
                    base.usuario = request.user
                    base.actualizado_en = timezone.now()
                
                    base.save()

                    messages.success(request, f'Base actualizada en ${monto}')

                return redirect('gestionar_bases') 
            
            except (ValueError, TypeError) as e:

                messages.error(request, f'Error: {str(e)}')
                return redirect('editar_base', base_id=base_id)
    
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'bases/editar_base.html', {'base': base})

# =======================
# RRETIROS DE CAJA
# =======================
# **contemplar retiros por medios de pago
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

                retiros = query_date_range.calc(query_date_config)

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
        if request.method == 'POST':

            monto = request.POST.get('retiro_monto')
            observacion = request.POST.get('retiro_observacion')

            try:

                if monto_observation_required.verify(monto, observacion, True):

                    retiro = Retiro(
                        retiro_monto=monto,
                        retiro_observacion=observacion,
                        usuario=request.user
                    )

                    retiro.save()

                    messages.success(request, f'Retiro "{observacion}" guardado.')

                    return redirect('gestionar_retiros')
            
            except (ValueError, TypeError) as e:

                messages.error(request, f'Error: {str(e)}')
                return redirect('agregar_retiro')

    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'retiros/agregar_retiro.html')

@login_required
@base_today_required
def editar_retiro(request, retiro_id):
    try:

        if request.method == 'POST':

            retiro = get_object_or_404(Retiro, id=retiro_id)

            monto = request.POST.get('retiro_monto')
            observacion = request.POST.get('retiro_observacion')

            try:
                if monto_observation_required.verify(monto, observacion, True):
                
                    now = timezone.now()
                    
                    retiro.retiro_monto = monto
                    retiro.retiro_observacion = observacion
                    retiro.usuario = request.user
                    retiro.actualizado_en = now

                    retiro.save()

                    messages.success(request, f'Retiro "{observacion}" actualizado.')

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

# ** Implementacion de tarjeta
# =======================
# ARQUEO DE CAJA
# =======================
@login_required
@base_today_required
def arqueo_caja(request):
    try:

        fecha_inicio, fecha_fin = get_date_range.get(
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

# ** Implementacion de tarjeta
# =======================
# CIERRES DE CAJA
# =======================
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

                cierres = query_date_range.calc(query_date_config)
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

        if request.method == 'POST':

            us_caja = request.POST.get('us_caja')
            obs_cierre = request.POST.get('obs_cierre')

            if not us_caja or us_caja.strip() == "":

                messages.warning(request, f'El valor del monto es requerido')

                return redirect('agregar_cierre')
            
            us_caja = int(us_caja)

            if us_caja < 0:

                messages.warning(request, f'El valor del monto "{us_caja}" no es valido.')
                
                return redirect('agregar_cierre')
            
            cierre = Cierre(
                base_cierre=total_base,
                retiros_cierre=total_retiros,
                vEfectivo_cierre=total_efectivo,
                vNequi_cierre=total_nequi,
                vDavip_cierre=total_davip,
                #'total_tarjeta': total_tarjeta,
                vTotal_cierre=total_ventas,
                tCaja_cierre=total_caja,
                us_caja=us_caja,
                obs_cierre=obs_cierre,
                usuario = request.user
            )

            cierre.save()

            messages.success(request, f'El cierre fue grabado en ${us_caja}')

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
        'total_caja': total_caja,
        'fecha_inicio': fecha_inicio.date(),
        'fecha_fin': fecha_fin.date(),
    })

@login_required
@base_today_required
def editar_cierre(request, cierre_id):
    try:

        cierre = get_object_or_404(Cierre, id=cierre_id)

        if request.method == 'POST':
            
            us_caja = request.POST.get('us_caja')
            obs_cierre = request.POST.get('obs_cierre')

            if not us_caja or us_caja.strip() == "":

                messages.warning(request, f'El valor del monto es requerido.')

                return redirect('editar_cierre', cierre_id=cierre_id)

            us_caja = int(us_caja)

            if us_caja < 0 :

                messages.warning(request, f'El valor del monto "{us_caja}" no es valido.')

                return redirect('editar_cierre', cierre_id=cierre_id)

            if us_caja == cierre.us_caja:

                messages.warning(request, f'El valor del monto "{us_caja}" no puede ser el mismo.')
                
                return redirect('editar_cierre', cierre_id=cierre_id)

            if not obs_cierre or obs_cierre.strip() == "":

                messages.warning(request, f'La observacion es requerida.')
                                    
                return redirect('editar_cierre', cierre_id=cierre_id)
            
            cierre.us_caja = us_caja
            cierre.obs_cierre = obs_cierre
            cierre.usuario = request.user
            cierre.actualizado_en = timezone.now()

            cierre.save()

            messages.success(request, f'El cierre fue actualizado en ${us_caja}')
            
            return redirect('gestionar_cierres')
                
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    return render(request, 'cierres/editar_cierre.html', {'cierre': cierre})

# ** Finalizados
# =======================
# GRUPOS
# =======================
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
    
    return render(request, 'grupos/gestionar_grupos.html', {'grupos': grupos})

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

    return render(request, 'grupos/agregar_grupo.html')
    
@login_required
@base_today_required
def editar_grupo(request, grupo_id):
    try:

        if request.method == 'POST':

            grupo = get_object_or_404(Grupo, id=grupo_id)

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
    
    return render(request, 'grupos/editar_grupo.html', {'grupo': grupo})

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

# ** Finalizados
# =======================
# MESAS
# =======================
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


# =======================
# INVENTARIOS
# =======================
@login_required
@base_today_required
def gestionar_inventarios(request):
    try:
        if request.method == 'GET':
            pass

    except Exception as e:
    
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'inventarios/principal.html')

# UNIDADES MEDIDA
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

#TIPOS INSUMO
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

#INSUMOS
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
            stock = request.POST.get('stock_insumo')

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

                if not stock or float(stock) < 0:
                
                    messages.warning(request, 'El valor stock del insumo es invalido.')
                    
                    return redirect('agregar_insumo')

                tipo = TipoInsumo.objects.get(id=tipo_id)

                unid_medida = UnidadMedida.objects.get(id=unid_medida_id)

                insumo = Insumo(
                    nombre=nombre,
                    tipo=tipo,
                    unidad_medida=unid_medida,
                    stock=stock,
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
                
                if not nombre or not nombre.strip():

                    messages.warning(request, 'El nombre del insumo es requerido.')
                   
                    return redirect('editar_insumo', insumo_id=insumo_id)

                if not tipo_id or not tipo_id.strip():
                
                    messages.warning(request, 'El tipo del insumo es requerido.')
                    
                    return redirect('editar_insumo', insumo_id=insumo_id)


                if not unid_medida_id or not unid_medida_id.strip():
                
                    messages.warning(request, 'La unidad de medida del insumo es requerida.')
                    
                    return redirect('editar_insumo', insumo_id=insumo_id)

                tipo = TipoInsumo.objects.get(id=tipo_id)
                unid_medida = UnidadMedida.objects.get(id=unid_medida_id)

                insumo.nombre=nombre
                insumo.tipo=tipo
                insumo.unidad_medida=unid_medida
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
    
    return redirect('gestionar_insumo')

#MOVIMIENTOS INVENTARIO
@login_required
@base_today_required
def gestionar_movimientos(request):
    try:
        query = request.GET.get("q", "")

        fecha_inicio = request.GET.get('fecha_inicio')
        fecha_fin = request.GET.get('fecha_fin')

        insumos = Insumo.objects.all()
    
        if fecha_inicio and fecha_fin:

            query_date_config = {
                'start': fecha_inicio,
                'end': fecha_fin,
                'data': insumos
            }

            insumos = query_date_range.calc(query_date_config)


        if query:
            insumos = insumos.filter(nombre__icontains=query)

        insumos = insumos.order_by("nombre")[:500]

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

# !!ADAPTAR A POST DE SWEET ALERT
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

            # Validar tipo
            if tipo not in (
                MovimientoInsumo.ENTRADA,
                MovimientoInsumo.SALIDA,
            ):
                
                messages.warning(request, 'Tipo de movimeinto invalido.')
                                            
                return redirect('gestionar_movimientos')

            # Validar cantidad
            try:
                cantidad = Decimal(cantidad.replace(',', '.'))

            except (InvalidOperation, TypeError, AttributeError):

                messages.warning(request, 'Cantidad no válida.')

                return redirect('gestionar_movimientos')

            if cantidad <= 0:

                messages.warning(request, 'Cantidad debe ser mayor a 0.')
                                                                    
                return redirect('gestionar_movimientos')

            # SALIDA
            if tipo == MovimientoInsumo.SALIDA:
                
                if cantidad > insumo.stock:

                    messages.warning(request, f'No hay suficiente cantidad disponible: {str(insumo.stock)}')
                                                                                    
                    return redirect('gestionar_movimientos')
                
                insumo.stock -= cantidad
                insumo.actualizado_en = timezone.now()

            # ENTRADA
            elif tipo == MovimientoInsumo.ENTRADA:

                insumo.stock += cantidad
                insumo.actualizado_en = timezone.now()

            # Guardar nuevo stock y actualizar fecha de movimiento
            insumo.save(update_fields=["stock", "actualizado_en"])

            # Registrar movimiento
            movimiento = MovimientoInsumo.objects.create(
                insumo=insumo,
                tipo=tipo,
                cantidad=cantidad,
                observacion=observacion,
                usuario=request.user if request.user.is_authenticated else None,
                actualizado_en=timezone.now()
            )

            messages.success(request, 'La cantidad del insumo ha sido actualizada con exito')

            return redirect('gestionar_movimientos')

    except Exception as e:
            return render(request, 'errores/error_general.html', {'error_message': str(e)})



#PRODUCTOS
@login_required
@base_today_required
def gestionar_productos(request):
    try:
        productos = Producto.objects.all().order_by('nombre_producto')
        grupos = Grupo.objects.all()

        query = request.GET.get('q', '')

        grupo_id = request.GET.get('grupo', '')

        if query:

            productos = productos.filter(nombre_producto__icontains=query)
        if grupo_id:
            productos = productos.filter(grupo_id=grupo_id)
    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    return render(request, 'productos/gestionar_productos.html', {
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
            precio = request.POST.get('precio_producto')
            descripcion = request.POST.get('descripcion_producto')
            grupo_id = request.POST.get('grupo_producto')

            try:

                if not nombre or not nombre.strip():
                    raise ValueError('El nombre del producto es requerido')
                if not precio or not precio.strip():
                    raise ValueError('El precio del producto es requerido')
                if not grupo_id:
                    raise ValueError('Debe asignar un grupo al producto')
                precio = int(precio)
                if precio < 0:
                    raise ValueError(f'{precio} no es un valor válido')
                
                grupo = Grupo.objects.get(id=grupo_id)

                producto = Producto(
                    nombre_producto=nombre,
                    descripcion=descripcion,
                    precio=precio,
                    grupo=grupo,
                    usuario=request.user
                )

                producto.save()

                messages.success(request, f'Producto "{nombre}" agregado exitosamente.')

                return redirect('gestionar_productos')
            
            except (ValueError, TypeError) as e:

                messages.error(request, f'Error: {str(e)}')
                return redirect('agregar_producto')
        
    except Exception as e:

        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    grupos = Grupo.objects.all()

    return render(request, 'productos/agregar_producto.html', {'grupos': grupos})

@login_required
@base_today_required
def editar_producto(request, producto_id):
    try:
        producto = get_object_or_404(Producto, id=producto_id)
        if request.method == 'POST':
            nombre = request.POST.get('nombre_producto')
            precio = request.POST.get('precio_producto')
            descripcion = request.POST.get('descripcion_producto')
            grupo_id = request.POST.get('grupo_producto')
            usuario = request.user
            try:
                if not nombre or not nombre.strip():
                    raise ValueError('El nombre del producto es requerido')
                if not precio or not precio.strip():
                    raise ValueError('El precio del producto es requerido')
                if not grupo_id:
                    raise ValueError('Debe asignar un grupo al producto')
                precio = int(precio)
                if precio < 0:
                    raise ValueError(f'{precio} no es un valor válido')
                now = timezone.now()
                precio = int(precio)
                grupo = Grupo.objects.get(id=grupo_id)
                producto.nombre_producto = nombre
                producto.descripcion = descripcion
                producto.precio = precio
                producto.grupo = grupo
                producto.usuario = usuario
                producto.actualizado_en = now
                producto.save()
                messages.success(request, f'Producto "{nombre}" actualizado exitosamente.')
                return redirect('gestionar_productos')
            except (ValueError, TypeError) as e:
                messages.error(request, f'Error: {str(e)}')
                return redirect('editar_producto', producto_id=producto_id)
            
    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    grupos = Grupo.objects.all()
    return render(request, 'productos/editar_producto.html', {
        'producto': producto,
        'grupos': grupos,
        'grupo_producto': producto.grupo.id,
    })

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

#PEDIDOS
@login_required
@base_today_required
def gestionar_pedidos(request):
    try:
        pedidos = Pedido.objects.all().order_by('-numero_pedido')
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
            mesa_id = request.POST.get('mesa')
            estado = request.POST.get('estado')
            nuevos_productos = request.POST.get('productos')
            mesa = get_object_or_404(Mesa, numero_mesa=mesa_id)
            # Validar: existencia de al menos 1 producto, existencia de mesa,existencia de pedido en mesa
            if mesa.estado_mesa != 0:
                messages.error(request, f'Error: La mesa {numero_mesa}, ya cuenta con un pedido en curso')
                return redirect('index')
            try:
                productos = json.loads(nuevos_productos)
                if not productos:
                    raise ValueError("Debe seleccionar al menos 1 producto para esta accion")
                if not mesa_id:
                    raise ValueError("Esta mesa no existe")
            except (ValueError) as e:
                messages.error(request, f'Error: {str(e)}')
                return redirect('agregar_pedido', numero_mesa=numero_mesa)
            # Obtener el siguiente número de pedido
            ultimo_pedido = Pedido.objects.order_by('numero_pedido').last()
            siguiente_numero_pedido = ultimo_pedido.numero_pedido + 1 if ultimo_pedido else 1
            # Crear el pedido antes de agregar productos
            pedido = Pedido.objects.create(
                numero_pedido=siguiente_numero_pedido,
                mesa=mesa,
                total_pedido=0,  # Se actualizará después
                estado_pedido=int(estado),
                usuario=request.user
            )
            # Calcular total del pedido y asociar productos
            total_pedido = 0
            for producto_id, cantidad in productos.items():
                try:
                    cantidad = int(cantidad)
                    if cantidad > 0:
                        producto = get_object_or_404(Producto, id=producto_id)
                        PedidoProducto.objects.create(pedido=pedido, producto=producto, cantidad=cantidad)
                        total_pedido += producto.precio * cantidad
                except (ValueError, Producto.DoesNotExist):
                    messages.error(request, f'Error con el producto ID {producto_id}')
                    return redirect('agregar_pedido', numero_mesa=numero_mesa)
            # Actualizar total del pedido
            pedido.total_pedido = total_pedido
            pedido.save()
            # Actualizar estado de la mesa segun la accion
            if int(estado) != 1:
                mesa.estado_mesa = 0
                mesa.pedido_asociado = None
                messages.success(request, f'Mesa {numero_mesa}, Pedido #{siguiente_numero_pedido}, finalizado exitosamente')
                now = timezone.now()
                pedido.actualizado_en = now
                pedido.save()
            else:
                mesa.estado_mesa = 1
                mesa.pedido_asociado = siguiente_numero_pedido
                messages.info(request, f'Mesa {numero_mesa}, Pedido #{siguiente_numero_pedido}, comandado exitosamente')
            mesa.save()
            return redirect('barra')

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
        
    #Cargar datos para la plantilla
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
        'siguiente_numero_pedido': siguiente_numero_pedido
    })

@login_required
@base_today_required
def ver_pedido(request, numero_pedido):
    try:
        pedido = Pedido.objects.get(numero_pedido=numero_pedido)
        productos_con_cantidades = []
        # Recorrer los productos del pedido y obtener la cantidad de la tabla intermedia
        for producto in pedido.productos.all():
            cantidad = PedidoProducto.objects.get(pedido=pedido, producto=producto).cantidad
            total_producto = producto.precio * cantidad
            productos_con_cantidades.append({
                'producto': producto,
                'cantidad': cantidad,
                'total_producto': total_producto
            })

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    
    # Cargar datos a la plantilla
    return render(request, 'pedidos/ver_pedido.html', {
        'pedido': pedido,
        'productos_con_cantidades': productos_con_cantidades,
    })

@login_required
@base_today_required
def editar_pedido(request, numero_pedido):
    pedido = get_object_or_404(Pedido, numero_pedido=numero_pedido)
    try:
        if request.method == 'POST':
            nuevos_productos = request.POST.get('productos')
            mesa_pedido = request.POST.get('mesa')
            estado = request.POST.get('estado')
            #Validar: existencia de al menos 1 producto
            productos = json.loads(nuevos_productos)
            try:
                if not productos:
                    raise ValueError("Debe seleccionar al menos 1 producto para esta accion")
                if not mesa_pedido:
                    raise ValueError("Esta mesa no existe")
            except (ValueError) as e:
                messages.error(request, f'Error: {str(e)}')
                return redirect('editar_pedido', numero_pedido=numero_pedido)
            # Limpiar productos existentes antes de actualizar
            PedidoProducto.objects.filter(pedido=pedido).delete()
            # Calcular total del pedido y asociar productos
            total_pedido = 0
            for producto_id, cantidad in productos.items():
                try:
                    cantidad = int(cantidad)
                    if cantidad > 0:
                        producto = get_object_or_404(Producto, id=producto_id)
                        PedidoProducto.objects.create(pedido=pedido, producto=producto, cantidad=cantidad)
                        total_pedido += producto.precio * cantidad
                except (ValueError, Producto.DoesNotExist):
                    messages.error(request, f'Error con el producto ID {producto_id}')
                    return redirect('editar_pedido', numero_pedido=numero_pedido)
            # Actualizar pedido
            now = timezone.now()
            pedido.total_pedido = total_pedido
            pedido.estado_pedido = int(estado)
            pedido.usuario = request.user
            pedido.actualizado_en = now
            pedido.save()
            # Actualizar estado de la mesa segun accion
            mesa = get_object_or_404(Mesa, numero_mesa=mesa_pedido)
            if int(estado) != 1:
                mesa.estado_mesa = 0
                mesa.pedido_asociado = None
                messages.success(request, f'Mesa {mesa_pedido}, Pedido #{numero_pedido}, finalizado exitosamente.')
            else:
                mesa.estado_mesa = 1
                mesa.pedido_asociado = pedido.numero_pedido
                messages.info(request, f'Mesa {mesa_pedido}, Pedido #{numero_pedido}, actualizado exitosamente.')
            mesa.save()
            return redirect('index')

    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})

    # Cargar datos actuales del pedido
    productos_pedido = PedidoProducto.objects.filter(pedido=pedido).select_related('producto')
    productos = Producto.objects.all().order_by('nombre_producto')
    grupos = Grupo.objects.all().order_by('nombre_grupo')

    # Preparar datos actuales para el formulario
    productos_actuales = {str(p.producto.id): p.cantidad for p in productos_pedido}
    productos_actuales_json = json.dumps(productos_actuales)

    # Calcular total de cada producto en el pedido
    for p in productos_pedido:
        p.precio_total = p.producto.precio * p.cantidad

    return render(request, 'pedidos/editar_pedido.html', {
        'grupos': grupos,
        'pedido': pedido,
        'productos': productos,
        'mesa_seleccionada': pedido.mesa.numero_mesa,
        'productos_pedido': productos_pedido,
        'productos_actuales': productos_actuales_json,
    })

@login_required
@base_today_required
def eliminar_pedido(request, numero_pedido):
    try:
        pedido = get_object_or_404(Pedido, numero_pedido=numero_pedido)
        pedido.delete()
        messages.success(request, f'Pedido #{numero_pedido} eliminado exitosamente')
    except Exception as e:
        return render(request, 'errores/error_general.html', {'error_message': str(e)})
    return redirect('gestionar_pedidos')



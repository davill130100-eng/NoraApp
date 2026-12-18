from django.urls import path
from . import views

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # **===========================
    # ** DASHBOARD
    # **===========================
    path('', views.index, name='index'),

    # **===========================
    # ** BARRA
    # **===========================
    path('barra/', views.barra, name='barra'),
    path('api/mesas/', views.obtener_mesas, name='obtener_mesas'),

    # **===========================
    # ** BASES
    # **===========================
    path('bases/', views.gestionar_bases, name='gestionar_bases'),
    path('bases/agregar/', views.agregar_base, name='agregar_base'),
    path('bases/editar/<int:base_id>/', views.editar_base, name='editar_base'),

    # **===========================
    # ** RETIROS
    # **===========================
    path('retiros/', views.gestionar_retiros, name='gestionar_retiros'),
    path('retiros/agregar/', views.agregar_retiro, name='agregar_retiro'),
    path('retiros/editar/<int:retiro_id>/', views.editar_retiro, name='editar_retiro'),
    path('retiros/eliminar/<int:retiro_id>/', views.eliminar_retiro, name='eliminar_retiro'),

    # **===========================
    # ** ARQUEOS
    # **===========================
    path('arqueos/', views.arqueo_caja, name='arqueo_caja'),

    # **===========================
    # ** INVENTARIOS
    # **===========================
    path('inventarios/principal/', views.gestionar_inventarios, name='gestionar_inventarios'),

    # ** UNIDADES MEDIDA
    path('inventarios/unidades/', views.gestionar_unidades_medida, name='gestionar_unidades'),
    path('inventarios/unidades/agregar/', views.agregar_unidad, name='agregar_unidad'),
    path('inventarios/unidades/editar/<int:unidad_id>/', views.editar_unidad, name='editar_unidad'),
    path('inventarios/unidades/eliminar/<int:unidad_id>/', views.eliminar_unidad, name='eliminar_unidad'),

    # ** TIPOS INSUMO
    path('inventarios/tipos_insumo/', views.gestionar_tipos_insumo, name='gestionar_tipos_insumo'),
    path('inventarios/tipos_insumo/agregar/', views.agregar_tipo_insumo, name='agregar_tipo_insumo'),
    path('inventarios/tipos_insumo/editar/<int:tp_insumo_id>/', views.editar_tipo_insumo, name='editar_tipo_insumo'),
    path('inventarios/tipos_insumo/eliminar/<int:tp_insumo_id>/', views.eliminar_tipo_insumo, name='eliminar_tipo_insumo'),

    # ** INSUMOS
    path('inventarios/insumos/', views.gestionar_insumos, name='gestionar_insumos'),
    path('inventarios/insumos/agregar/', views.agregar_insumo, name='agregar_insumo'),
    path('inventarios/insumos/editar/<int:insumo_id>/', views.editar_insumo, name='editar_insumo'),
    path('inventarios/insumos/eliminar/<int:insumo_id>/', views.eliminar_insumo, name='eliminar_insumo'),

    # ** MOVIMIENTOS INVENTARIO
    path('inventarios/movimientos/', views.gestionar_movimientos, name='gestionar_movimientos'),
    path('inventarios/movimientos/registrar/', views.registrar_movimiento, name='registrar_movimiento'),
    path('inventarios/movimientos/ver/<int:movimiento_id>/', views.ver_movimiento, name='ver_movimiento'),

    # **===========================
    # ** GESTION PRODUCTOS
    # **===========================
    path('gestion_productos/principal/', views.gestion_productos, name='gestion_productos'),

    # ** GRUPOS
    path('grupos/', views.gestionar_grupos, name='gestionar_grupos'),
    path('grupos/agregar/', views.agregar_grupo, name='agregar_grupo'),
    path('grupos/editar/<int:grupo_id>/', views.editar_grupo, name='editar_grupo'),
    path('grupos/eliminar/<int:grupo_id>/', views.eliminar_grupo, name='eliminar_grupo'),

    # ** PRODUCTOS
    path('productos/', views.gestionar_productos, name='gestionar_productos'),
    path('productos/agregar/', views.agregar_producto, name='agregar_producto'),
    path('productos/editar/<int:producto_id>/', views.editar_producto, name='editar_producto'),

    path('productos/eliminar/<int:producto_id>/', views.eliminar_producto, name='eliminar_producto'),

    # **===========================
    # ** MESAS
    # **===========================
    path('mesas/', views.gestionar_mesas, name='gestionar_mesas'),
    path('mesas/agregar/', views.agregar_mesa, name='agregar_mesa'),
    path('mesas/editar/<int:mesa_id>/', views.editar_mesa, name='editar_mesa'),
    path('mesas/eliminar/<int:mesa_id>/', views.eliminar_mesa, name='eliminar_mesa'),

    # **===========================
    # ** PEDIDOS
    # **===========================
    path('pedidos/', views.gestionar_pedidos, name='gestionar_pedidos'),
    path('barra/pedidos/agregar/<int:numero_mesa>/', views.agregar_pedido, name='agregar_pedido'),
    path('pedidos/ver/<int:numero_pedido>/', views.ver_pedido, name='ver_pedido'),
    path('barra/pedidos/editar/<int:numero_pedido>/', views.editar_pedido, name='editar_pedido'),
    path('pedidos/eliminar/<int:numero_pedido>/', views.eliminar_pedido, name='eliminar_pedido'),

    # **===========================
    # ** CIERRES
    # **===========================
    path('cierres/', views.gestionar_cierres, name='gestionar_cierres'),
    path('cierres/agregar/', views.agregar_cierre, name='agregar_cierre'),
    path('cierres/editar/<int:cierre_id>/', views.editar_cierre, name='editar_cierre'),

    # **===========================
    # ** CONFIGURACION POS
    # **===========================
    path("configuracion/pos/", views.configuracion_pos, name="configuracion_pos"),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
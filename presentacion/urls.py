from django.urls import include, path

from .vistas import administracion as a
from .vistas import cuentas, portal

_admin = [
    path("", a.dashboard, name="dashboard"),
    path("miembros/", a.miembros, name="miembros"),
    path("miembros/nuevo/", a.miembro_nuevo, name="miembro_nuevo"),
    path("miembros/<int:id_usuario>/editar/", a.miembro_editar, name="miembro_editar"),
    path("cargos/", a.cargos, name="cargos"),
    path("cargos/cuotas/", a.cuotas_generar, name="cuotas_generar"),
    path("cargos/extraordinario/", a.cargo_extraordinario, name="cargo_extraordinario"),
    path("pagos/", a.pagos, name="pagos"),
    path("pagos/nuevo/", a.pago_nuevo, name="pago_nuevo"),
    path("pagos/<int:id_pago>/", a.recibo, name="recibo"),
    path("egresos/", a.egresos, name="egresos"),
    path("egresos/nuevo/", a.egreso_nuevo, name="egreso_nuevo"),
    path("cortes/", a.cortes, name="cortes"),
    path("cortes/guardar/", a.corte_guardar, name="corte_guardar"),
]
_portal = [
    path("", portal.estado_cuenta, name="estado_cuenta"),
    path("pagos/", portal.pagos, name="pagos"),
    path("pagos/<int:id_pago>/", portal.recibo, name="recibo"),
]
urlpatterns = [
    path("", cuentas.inicio, name="inicio"),
    path("ingresar/", cuentas.ingresar, name="login"),
    path("salir/", cuentas.salir, name="logout"),
    path("cuenta/password/", cuentas.cambiar_password, name="cambiar_password"),
    path("panel/", include((_admin, "admin"))),      # solo ADMIN
    path("portal/", include((_portal, "portal"))),   # solo MIEMBRO
]

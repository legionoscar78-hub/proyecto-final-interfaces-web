"""Panel del administrador. Vistas delgadas: toman el actor, llaman a un servicio de negocio y dibujan el resultado."""
from datetime import date, datetime, time

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from dominio.excepciones import ReglaNegocioError
from dominio.modelos import ESTATUS
from negocio import cargos as cargos_svc
from negocio import cortes as cortes_svc
from negocio import egresos as egresos_svc
from negocio import miembros as miembros_svc
from negocio import pagos as pagos_svc
from negocio import tablero as tablero_svc
from presentacion import exportadores
from presentacion.formularios import (
    CuotasForm, EgresoForm, ExtraordinarioForm, GuardarCorteForm, MiembroEdicionForm, MiembroForm, PagoForm, RangoForm,
)
from presentacion.permisos import solo_admin


def _form(request, form, *, titulo, boton, cancelar, descripcion="", extra=None):
    return render(request, "formulario.html", {"form": form, "titulo": titulo, "boton": boton, "cancelar": cancelar,
                                               "descripcion": descripcion, **(extra or {})})


def _fecha_hora(d: date | None) -> datetime | None:
    """La fecha capturada (sin hora) se guarda al mediodía si es pasada, y con la hora actual si es hoy."""
    if d is None:
        return None
    return datetime.now().replace(microsecond=0) if d == date.today() else datetime.combine(d, time(12, 0))


# --------------------------------------------------------------------------------------------- consulta
@solo_admin
def dashboard(request):
    return render(request, "admin/dashboard.html", tablero_svc.obtener(request.actor))


@solo_admin
def miembros(request):
    return render(request, "admin/miembros.html", {"miembros": miembros_svc.listar(request.actor)})


@solo_admin
def cargos(request):
    estatus = request.GET.get("estatus", "")
    return render(request, "admin/cargos.html", {"cargos": cargos_svc.listar(request.actor, estatus), "estatus": estatus, "estatuses": ESTATUS})


@solo_admin
def pagos(request):
    return render(request, "admin/pagos.html", {"pagos": pagos_svc.listar(request.actor)})


@solo_admin
def recibo(request, id_pago):
    pago, detalle = pagos_svc.obtener_recibo(request.actor, id_pago)
    return render(request, "recibo.html", {"pago": pago, "detalle": detalle, "volver": "admin:pagos"})


@solo_admin
def egresos(request):
    return render(request, "admin/egresos.html", {"egresos": egresos_svc.listar(request.actor)})


# ------------------------------------------------------------------------------------------------ altas
@solo_admin
@require_http_methods(["GET", "POST"])
def miembro_nuevo(request):
    form = MiembroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            miembros_svc.registrar(request.actor, d["numero_socio"], d["nombre_completo"], d["correo"], d["password"], d["cuota_mensual_base"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Miembro {d['nombre_completo']} registrado.")
            return redirect("admin:miembros")
    return _form(request, form, titulo="Nuevo miembro", boton="Registrar miembro", cancelar="admin:miembros")


@solo_admin
@require_http_methods(["GET", "POST"])
def miembro_editar(request, id_usuario):
    m = miembros_svc.obtener(request.actor, id_usuario)          # 404 si no existe (los admin no se editan aquí)
    form = MiembroEdicionForm(request.POST or None, initial={**m})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            miembros_svc.editar(request.actor, id_usuario, d["numero_socio"], d["nombre_completo"], d["correo"],
                                d["cuota_mensual_base"], d["activo"], d["nueva_password"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Datos de {d['nombre_completo']} actualizados.")
            return redirect("admin:miembros")
    return _form(request, form, titulo=f"Editar a {m['nombre_completo']}", boton="Guardar cambios", cancelar="admin:miembros")


@solo_admin
@require_http_methods(["GET", "POST"])
def cuotas_generar(request):
    hoy = date.today()
    form = CuotasForm(request.POST or None, initial={"mes": hoy.month, "anio": hoy.year})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            n = cargos_svc.generar_cuotas_mensuales(request.actor, d["mes"], d["anio"], d["fecha_vencimiento"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Se emitieron {n} cuota(s)." if n else "Ese periodo ya estaba generado para todos: no se duplicó nada.")
            return redirect("admin:cargos")
    return _form(request, form, titulo="Generar cuotas del mes", boton="Generar cuotas", cancelar="admin:cargos",
                 descripcion="Crea la cuota mensual de cada miembro activo. Repetir un periodo no duplica cargos.")


@solo_admin
@require_http_methods(["GET", "POST"])
def cargo_extraordinario(request):
    form = ExtraordinarioForm(request.POST or None, miembros=miembros_svc.listar_activos(request.actor))
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            n = cargos_svc.generar_extraordinario(request.actor, d["concepto"], d["monto"], d["id_usuario"], d["fecha_vencimiento"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Cargo emitido a {n} miembro(s).")
            return redirect("admin:cargos")
    return _form(request, form, titulo="Cargo extraordinario", boton="Emitir cargo", cancelar="admin:cargos",
                 descripcion="Para eventos, multas, certificaciones, reparaciones… a un miembro o a todo el padrón activo.")


@solo_admin
@require_http_methods(["GET", "POST"])
def pago_nuevo(request):
    """Paso 1: elegir miembro. Paso 2: capturar el recibo con el abono a cada cargo abierto (parcialidades)."""
    activos = miembros_svc.listar_activos(request.actor)
    try:
        id_miembro = int(request.GET.get("miembro", ""))
    except ValueError:
        return render(request, "admin/pago_elegir.html", {"miembros": activos})
    miembro = miembros_svc.obtener(request.actor, id_miembro)
    abiertos = pagos_svc.cargos_abiertos(request.actor, id_miembro)
    form = PagoForm(request.POST or None, cargos=abiertos)
    if request.method == "POST" and form.is_valid():
        try:
            folio = pagos_svc.registrar_pago(request.actor, id_miembro, form.cleaned_data["metodo_pago"], form.cleaned_data["referencia"], form.abonos())
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"Pago registrado. Recibo #{folio}.")
            return redirect("admin:recibo", id_pago=folio)
    return render(request, "admin/pago_nuevo.html", {"form": form, "miembro": miembro, "cargos": abiertos,
                                                      "campos_abono": [(c, form[f"abono_{c['id_cargo']}"]) for c in abiertos]})


@solo_admin
@require_http_methods(["GET", "POST"])
def egreso_nuevo(request):
    form = EgresoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        try:
            egresos_svc.registrar(request.actor, d["concepto"], d["categoria"], d["monto"], _fecha_hora(d["fecha"]), d["comprobante_ref"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Egreso registrado: ya está descontado del fondo.")
            return redirect("admin:egresos")
    return _form(request, form, titulo="Registrar egreso", boton="Registrar egreso", cancelar="admin:egresos",
                 extra={"sugerencias": egresos_svc.categorias(request.actor)})


# ---------------------------------------------------------------------------------------- corte de caja
@solo_admin
def cortes(request):
    """Corte por rango de fechas: pantalla, exportación (?formato=csv|pdf) e historial de cortes guardados."""
    hoy = date.today()
    form = RangoForm(request.GET) if request.GET.get("fecha_inicio") else RangoForm(initial={"fecha_inicio": hoy.replace(day=1), "fecha_fin": hoy})
    contexto = {"form": form, "guardados": cortes_svc.listar_guardados(request.actor)}
    if form.is_bound and form.is_valid():
        try:
            corte = cortes_svc.consultar(request.actor, form.cleaned_data["fecha_inicio"], form.cleaned_data["fecha_fin"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            if request.GET.get("formato") == "csv":
                return exportadores.corte_a_csv(corte)
            if request.GET.get("formato") == "pdf":
                return exportadores.corte_a_pdf(corte)
            contexto["corte"] = corte
    return render(request, "admin/cortes.html", contexto)


@solo_admin
@require_POST
def corte_guardar(request):
    form = GuardarCorteForm(request.POST)
    if not form.is_valid():
        messages.error(request, "No se pudo guardar el corte: " + " ".join(e for es in form.errors.values() for e in es))
        return redirect("admin:cortes")
    d = form.cleaned_data
    destino = f"{reverse('admin:cortes')}?fecha_inicio={d['fecha_inicio']:%Y-%m-%d}&fecha_fin={d['fecha_fin']:%Y-%m-%d}"
    try:
        folio = cortes_svc.guardar(request.actor, d["fecha_inicio"], d["fecha_fin"], d["observaciones"])
    except ReglaNegocioError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, f"Corte #{folio} guardado.")
    return redirect(destino)

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from dominio.excepciones import ReglaNegocioError
from dominio.modelos import ADMIN
from negocio import autenticacion
from presentacion.formularios import CambiarPasswordForm, LoginForm
from presentacion.permisos import autenticado


def _destino(rol):
    return "admin:dashboard" if rol == ADMIN else "portal:estado_cuenta"


@autenticado
def inicio(request):
    return redirect(_destino(request.actor.rol))


def ingresar(request):
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        actor = autenticacion.autenticar(form.cleaned_data["correo"], form.cleaned_data["password"])
        if actor is None:
            form.add_error(None, "Correo o contraseña incorrectos.")     # genérico: no revela qué falló
        else:
            request.session.flush()                                      # sesión nueva: evita fijación de sesión
            request.session["uid"], request.session["rol"] = actor.id_usuario, actor.rol
            return redirect(_destino(actor.rol))
    return render(request, "cuentas/login.html", {"form": form})


@require_POST
def salir(request):
    request.session.flush()
    return redirect("login")


@autenticado
def cambiar_password(request):
    form = CambiarPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            autenticacion.cambiar_mi_password(request.actor, form.cleaned_data["actual"], form.cleaned_data["nueva"])
        except ReglaNegocioError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, "Tu contraseña fue actualizada.")
            return redirect(_destino(request.actor.rol))
    return render(request, "formulario.html", {"form": form, "titulo": "Cambiar mi contraseña", "boton": "Guardar",
                                               "cancelar": _destino(request.actor.rol)})

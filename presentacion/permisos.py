"""Control de acceso en la capa web: sesión iniciada + rol. El negocio vuelve a exigir el rol (defensa en profundidad)."""
from functools import wraps

from django.shortcuts import redirect

from dominio.excepciones import PermisoDenegadoError
from dominio.modelos import ADMIN, MIEMBRO
from negocio import autenticacion


def _cargar(request):
    """Revalida la sesión contra la BD en cada petición (baja o cambio de rol = sesión inválida)."""
    uid = request.session.get("uid")
    actor = autenticacion.cargar_actor(uid) if uid else None
    if actor is None or actor.rol != request.session.get("rol"):
        request.session.flush()
        return None
    request.actor = actor
    return actor


def autenticado(vista):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if _cargar(request) is None:
            return redirect("login")
        return vista(request, *args, **kwargs)
    return envoltura


def _rol(rol):
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            actor = _cargar(request)
            if actor is None:
                return redirect("login")
            if actor.rol != rol:
                raise PermisoDenegadoError("Tu rol no permite ver esta página.")
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador


solo_admin = _rol(ADMIN)
solo_miembro = _rol(MIEMBRO)

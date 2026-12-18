"""Autorización por rol (RBAC). Cada servicio la vuelve a exigir: no depende de que la vista ya lo hiciera."""
from dominio.excepciones import PermisoDenegadoError
from dominio.modelos import ADMIN, MIEMBRO, Actor


def exigir_admin(actor: Actor) -> None:
    if actor is None or actor.rol != ADMIN:
        raise PermisoDenegadoError("Operación reservada al administrador.")


def exigir_miembro(actor: Actor) -> None:
    if actor is None or actor.rol != MIEMBRO:
        raise PermisoDenegadoError("Operación reservada a miembros.")

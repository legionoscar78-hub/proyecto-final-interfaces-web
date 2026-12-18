import re
from decimal import Decimal

from dominio import seguridad
from dominio.excepciones import NoEncontradoError, ReglaNegocioError
from dominio.modelos import Actor
from persistencia import usuarios

from .autorizacion import exigir_admin

_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalizar(numero_socio, nombre, correo, cuota: Decimal):
    numero_socio = (numero_socio or "").strip()
    nombre = " ".join((nombre or "").split())
    correo = (correo or "").strip().lower()
    if not numero_socio or len(numero_socio) > 20:
        raise ReglaNegocioError("El número de socio es obligatorio (máximo 20 caracteres).")
    if not nombre or len(nombre) > 120:
        raise ReglaNegocioError("El nombre es obligatorio (máximo 120 caracteres).")
    if not _CORREO.match(correo) or len(correo) > 100:
        raise ReglaNegocioError("El correo electrónico no es válido.")
    if cuota < 0 or cuota != cuota.quantize(Decimal("0.01")):
        raise ReglaNegocioError("La cuota no puede ser negativa y admite máximo 2 decimales.")
    return numero_socio, nombre, correo


def listar(actor: Actor) -> list[dict]:
    exigir_admin(actor)
    return usuarios.listar_miembros()


def listar_activos(actor: Actor) -> list[dict]:
    return [m for m in listar(actor) if m["activo"]]


def obtener(actor: Actor, id_usuario: int) -> dict:
    exigir_admin(actor)
    miembro = usuarios.obtener_miembro(id_usuario)
    if miembro is None:
        raise NoEncontradoError("El miembro no existe.")
    return miembro


def registrar(actor: Actor, numero_socio, nombre, correo, password, cuota: Decimal) -> int:
    exigir_admin(actor)
    numero_socio, nombre, correo = _normalizar(numero_socio, nombre, correo, cuota)
    seguridad.validar_password(password)
    return usuarios.crear_miembro(numero_socio, nombre, correo, seguridad.hashear(password), cuota)


def editar(actor: Actor, id_usuario: int, numero_socio, nombre, correo, cuota: Decimal, activo: bool, nueva_password: str | None = None) -> None:
    """Edita datos y estado (activo = alta/baja lógica). La cuota nueva solo afecta a los cargos que se emitan después."""
    exigir_admin(actor)
    obtener(actor, id_usuario)
    numero_socio, nombre, correo = _normalizar(numero_socio, nombre, correo, cuota)
    nuevo_hash = None
    if nueva_password:
        seguridad.validar_password(nueva_password)
        nuevo_hash = seguridad.hashear(nueva_password)
    usuarios.actualizar_miembro(id_usuario, numero_socio, nombre, correo, cuota, activo, nuevo_hash)

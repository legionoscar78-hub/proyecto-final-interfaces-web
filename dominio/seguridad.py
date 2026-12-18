"""Contraseñas con bcrypt (hash con sal; nunca se guarda texto plano)."""
import bcrypt

from .excepciones import ReglaNegocioError

LONGITUD_MINIMA = 8
_MAX_BYTES = 72   # límite de bcrypt
_RELLENO = bcrypt.hashpw(b"relleno", bcrypt.gensalt(rounds=10))


def validar_password(password: str) -> None:
    if len(password or "") < LONGITUD_MINIMA:
        raise ReglaNegocioError(f"La contraseña debe tener al menos {LONGITUD_MINIMA} caracteres.")
    if len(password.encode("utf-8")) > _MAX_BYTES:
        raise ReglaNegocioError("La contraseña es demasiado larga (máximo 72 bytes).")


def hashear(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("ascii")


def verificar(password: str, hash_guardado: str) -> bool:
    crudo = (password or "").encode("utf-8")
    if len(crudo) > _MAX_BYTES or not hash_guardado:
        return False
    try:
        return bcrypt.checkpw(crudo, hash_guardado.encode("ascii"))
    except ValueError:
        return False


def gastar_tiempo() -> None:
    """Si el correo no existe se verifica igual contra un hash de relleno: el tiempo no delata qué correos hay."""
    bcrypt.checkpw(b"relleno", _RELLENO)

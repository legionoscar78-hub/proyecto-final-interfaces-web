"""Inicio de sesión: usuario activo + contraseña válida, con respuesta genérica ante cualquier fallo."""
from dominio import seguridad
from dominio.excepciones import ReglaNegocioError
from dominio.modelos import Actor
from persistencia import usuarios


def _actor(u: dict) -> Actor:
    return Actor(id_usuario=u["id_usuario"], nombre_completo=u["nombre_completo"], rol=u["rol"], correo=u["correo"])


def autenticar(correo: str, password: str) -> Actor | None:
    """None si el correo no existe, la contraseña es incorrecta o el usuario está de baja (sin distinguir el motivo)."""
    if not correo or not password:
        return None
    u = usuarios.buscar_por_correo(correo.strip())
    if u is None:
        seguridad.gastar_tiempo()
        return None
    if not seguridad.verificar(password, u["password_hash"]) or not u["activo"]:
        return None
    return _actor(u)


def cargar_actor(id_usuario: int) -> Actor | None:
    """Revalida la sesión en cada petición: una baja o un cambio de rol surten efecto de inmediato."""
    u = usuarios.obtener(id_usuario)
    return _actor(u) if u and u["activo"] else None


def cambiar_mi_password(actor: Actor, actual: str, nueva: str) -> None:
    u = usuarios.buscar_por_correo(actor.correo)
    if u is None or u["id_usuario"] != actor.id_usuario or not seguridad.verificar(actual, u["password_hash"]):
        raise ReglaNegocioError("La contraseña actual no es correcta.")
    seguridad.validar_password(nueva)
    if nueva == actual:
        raise ReglaNegocioError("La contraseña nueva debe ser distinta de la actual.")
    usuarios.cambiar_password(actor.id_usuario, seguridad.hashear(nueva))

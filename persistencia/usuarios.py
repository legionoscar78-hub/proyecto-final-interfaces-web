from dominio.excepciones import NoEncontradoError
from dominio.modelos import MIEMBRO

from .db import a_monto, dinero, ejecutar, filas, insertar, traducir_errores, una

_COLUMNAS = "id_usuario, numero_socio, nombre_completo, correo, rol, cuota_mensual_base, activo"


def buscar_por_correo(correo: str) -> dict | None:
    """Incluye el hash: solo lo usa el servicio de autenticación. El correo no distingue mayúsculas."""
    return una(f"SELECT {_COLUMNAS}, password_hash FROM usuarios WHERE lower(correo) = lower(%s)", [correo])


def obtener(id_usuario: int) -> dict | None:
    return una(f"SELECT {_COLUMNAS} FROM usuarios WHERE id_usuario = %s", [id_usuario])


def obtener_miembro(id_usuario: int) -> dict | None:
    return una(f"SELECT {_COLUMNAS} FROM usuarios WHERE id_usuario = %s AND rol = %s", [id_usuario, MIEMBRO])


def listar_miembros() -> list[dict]:
    """Miembros con su adeudo acumulado (suma de saldos pendientes de sus cargos)."""
    return [{**f, "saldo_pendiente": dinero(f["saldo_pendiente"])} for f in filas(
        f"SELECT {_COLUMNAS}, COALESCE((SELECT SUM(saldo_pendiente) FROM cargos c WHERE c.id_usuario = u.id_usuario), 0) AS saldo_pendiente"
        " FROM usuarios u WHERE rol = %s ORDER BY numero_socio", [MIEMBRO])]


def crear_miembro(numero_socio, nombre, correo, password_hash, cuota) -> int:
    with traducir_errores():
        return insertar(
            "INSERT INTO usuarios (numero_socio, nombre_completo, correo, password_hash, rol, cuota_mensual_base)"
            " VALUES (%s, %s, %s, %s, 'MIEMBRO', %s) RETURNING id_usuario",
            [numero_socio, nombre, correo, password_hash, a_monto(cuota)])


def actualizar_miembro(id_usuario, numero_socio, nombre, correo, cuota, activo, password_hash=None) -> None:
    with traducir_errores():
        sql = "UPDATE usuarios SET numero_socio = %s, nombre_completo = %s, correo = %s, cuota_mensual_base = %s, activo = %s"
        params = [numero_socio, nombre, correo, a_monto(cuota), bool(activo)]
        if password_hash:
            sql += ", password_hash = %s"
            params.append(password_hash)
        tocadas = ejecutar(sql + " WHERE id_usuario = %s AND rol = 'MIEMBRO'", params + [id_usuario])
    if tocadas == 0:
        raise NoEncontradoError("El miembro no existe.")


def cambiar_password(id_usuario: int, password_hash: str) -> None:
    ejecutar("UPDATE usuarios SET password_hash = %s WHERE id_usuario = %s", [password_hash, id_usuario])

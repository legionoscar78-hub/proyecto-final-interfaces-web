"""Acceso a PostgreSQL: consultas SQL parametrizadas, conversión de tipos y transacciones."""
from contextlib import contextmanager
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, connection, transaction

from dominio.excepciones import ReglaNegocioError

CENTAVOS = Decimal("0.01")


def dinero(valor) -> Decimal:
    """NUMERIC (o el resultado de un SUM/COALESCE, que puede venir sin decimales o como None) -> Decimal de 2 decimales."""
    return Decimal(valor or 0).quantize(CENTAVOS, ROUND_HALF_UP)


def a_monto(valor: Decimal) -> Decimal:
    """Normaliza un importe a 2 decimales antes de enviarlo a la BD."""
    return valor.quantize(CENTAVOS, ROUND_HALF_UP)


def ts(valor: datetime) -> datetime:
    """Marca de tiempo sin microsegundos (los pagos y egresos se registran al segundo)."""
    return valor.replace(microsecond=0)


def filas(sql: str, params=None) -> list[dict]:
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        columnas = [c[0] for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def una(sql: str, params=None) -> dict | None:
    resultado = filas(sql, params)
    return resultado[0] if resultado else None


def ejecutar(sql: str, params=None) -> int:
    """Ejecuta un INSERT/UPDATE/DELETE y devuelve cuántas filas afectó."""
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def insertar(sql: str, params=None) -> int:
    """Ejecuta un INSERT ... RETURNING <id> y devuelve ese id."""
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()[0]


@contextmanager
def transaccion():
    """Todo lo que ocurra dentro se confirma junto o se revierte junto (ACID). Se pueden anidar."""
    with transaction.atomic():
        yield


@contextmanager
def traducir_errores():
    """Convierte las violaciones de restricciones de la BD (CHECK/UNIQUE/triggers) en mensajes de negocio."""
    try:
        with transaction.atomic():
            yield
    except IntegrityError as error:
        diag = getattr(error.__cause__, "diag", None)
        restriccion = (diag.constraint_name or "") if diag else ""
        sqlstate = (diag.sqlstate or "") if diag else ""
        mensaje = (diag.message_primary if diag and diag.message_primary else str(error))
        if restriccion == "ux_usuarios_correo":
            raise ReglaNegocioError("Ya existe un usuario con ese correo.") from error
        if restriccion == "usuarios_numero_socio_key":
            raise ReglaNegocioError("Ya existe un miembro con ese número de socio.") from error
        if restriccion == "ux_cuota_por_periodo":
            raise ReglaNegocioError("Ese miembro ya tiene la cuota de ese periodo.") from error
        if sqlstate == "23514":                                   # CHECK
            raise ReglaNegocioError("Los datos no cumplen las restricciones de la base de datos.") from error
        if sqlstate == "23505":                                   # otro UNIQUE
            raise ReglaNegocioError("Ya existe un registro con esos datos.") from error
        if sqlstate == "23503":                                   # llave foránea
            raise ReglaNegocioError("El registro relacionado no existe.") from error
        raise ReglaNegocioError(mensaje) from error               # mensajes de los triggers (escritos por nosotros)

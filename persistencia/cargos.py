from datetime import date

from .db import a_monto, ejecutar, filas, traducir_errores, una

_SQL = ("SELECT c.*, u.numero_socio, u.nombre_completo FROM cargos c JOIN usuarios u ON u.id_usuario = c.id_usuario")


def listar(estatus: str | None = None) -> list[dict]:
    sql, params = _SQL, []
    if estatus:
        sql += " WHERE c.estatus = %s"
        params.append(estatus)
    return filas(sql + " ORDER BY c.fecha_emision DESC, c.id_cargo DESC", params)


def de_usuario(id_usuario: int) -> list[dict]:
    return filas(_SQL + " WHERE c.id_usuario = %s ORDER BY c.fecha_emision DESC, c.id_cargo DESC", [id_usuario])


def abiertos_de_usuario(id_usuario: int) -> list[dict]:
    return filas(_SQL + " WHERE c.id_usuario = %s AND c.saldo_pendiente > 0 ORDER BY c.fecha_emision, c.id_cargo", [id_usuario])


def obtener(id_cargo: int, bloquear: bool = False) -> dict | None:
    """Con bloquear=True la fila queda bloqueada (FOR UPDATE) hasta que termine la transacción: dos cobros
    simultáneos al mismo cargo se turnan en vez de pisarse el saldo."""
    return una(_SQL + " WHERE c.id_cargo = %s" + (" FOR UPDATE OF c" if bloquear else ""), [id_cargo])


def total_abierto() -> int:
    return una("SELECT COUNT(*) AS n FROM cargos WHERE saldo_pendiente > 0")["n"]


def generar_cuotas(mes: int, anio: int, concepto: str, emision: date, vencimiento: date | None) -> int:
    """Una cuota por cada miembro ACTIVO con cuota > 0. Es idempotente: quien ya la tiene se omite (índice único)."""
    with traducir_errores():
        return ejecutar(
            "INSERT INTO cargos (id_usuario, tipo_cargo, concepto, periodo_mes, periodo_anio,"
            "                    monto_total, monto_pagado, saldo_pendiente, estatus, fecha_emision, fecha_vencimiento)"
            " SELECT id_usuario, 'CUOTA_MENSUAL', %s, %s, %s, cuota_mensual_base, 0, cuota_mensual_base, 'PENDIENTE', %s::date, %s::date"
            "   FROM usuarios WHERE rol = 'MIEMBRO' AND activo AND cuota_mensual_base > 0"
            " ON CONFLICT DO NOTHING",
            [concepto, mes, anio, emision, vencimiento])


def crear_extraordinario(id_usuario: int | None, concepto: str, monto, emision: date, vencimiento: date | None) -> int:
    """A un miembro, o a TODOS los miembros activos si id_usuario es None."""
    filtro, extra = ("AND id_usuario = %s", [id_usuario]) if id_usuario else ("", [])
    with traducir_errores():
        return ejecutar(
            "INSERT INTO cargos (id_usuario, tipo_cargo, concepto, monto_total, monto_pagado, saldo_pendiente, estatus,"
            "                    fecha_emision, fecha_vencimiento)"
            f" SELECT id_usuario, 'EXTRAORDINARIO', %s, %s::numeric, 0, %s::numeric, 'PENDIENTE', %s::date, %s::date"
            f"   FROM usuarios WHERE rol = 'MIEMBRO' AND activo {filtro}",
            [concepto, a_monto(monto), a_monto(monto), emision, vencimiento] + extra)


def aplicar_abono(id_cargo: int, monto_pagado, saldo_pendiente, estatus: str) -> None:
    """Único camino que modifica monto_pagado/saldo/estatus (siempre dentro de la transacción del pago)."""
    ejecutar("UPDATE cargos SET monto_pagado = %s, saldo_pendiente = %s, estatus = %s WHERE id_cargo = %s",
             [a_monto(monto_pagado), a_monto(saldo_pendiente), estatus, id_cargo])

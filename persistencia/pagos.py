from .db import a_monto, ejecutar, filas, insertar, traducir_errores, ts, una

_ENCABEZADO = ("SELECT p.*, u.numero_socio, u.nombre_completo AS miembro, a.nombre_completo AS registrado_por_nombre"
               " FROM pagos p JOIN usuarios u ON u.id_usuario = p.id_usuario JOIN usuarios a ON a.id_usuario = p.registrado_por")


def listar(id_usuario: int | None = None, limite: int | None = None) -> list[dict]:
    sql, params = _ENCABEZADO, []
    if id_usuario is not None:
        sql += " WHERE p.id_usuario = %s"
        params.append(id_usuario)
    sql += " ORDER BY p.fecha_pago DESC, p.id_pago DESC"
    if limite:
        sql += f" LIMIT {int(limite)}"
    return filas(sql, params)


def obtener(id_pago: int, id_usuario: int | None = None) -> dict | None:
    """Con id_usuario, solo devuelve el recibo si es de ese miembro (propiedad validada en la propia consulta)."""
    sql, params = _ENCABEZADO + " WHERE p.id_pago = %s", [id_pago]
    if id_usuario is not None:
        sql += " AND p.id_usuario = %s"
        params.append(id_usuario)
    return una(sql, params)


def detalle(id_pago: int) -> list[dict]:
    return filas(
        "SELECT d.id_detalle, d.id_cargo, d.monto_abonado, c.concepto, c.estatus FROM detalle_pagos d"
        " JOIN cargos c ON c.id_cargo = d.id_cargo WHERE d.id_pago = %s ORDER BY d.id_detalle", [id_pago])


def crear_encabezado(id_usuario, registrado_por, fecha, total, metodo, referencia) -> int:
    with traducir_errores():
        return insertar(
            "INSERT INTO pagos (id_usuario, registrado_por, fecha_pago, monto_total_recibido, metodo_pago, referencia)"
            " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id_pago",
            [id_usuario, registrado_por, ts(fecha), a_monto(total), metodo, referencia])


def crear_detalle(id_pago: int, id_cargo: int, monto) -> None:
    with traducir_errores():
        ejecutar("INSERT INTO detalle_pagos (id_pago, id_cargo, monto_abonado) VALUES (%s, %s, %s)", [id_pago, id_cargo, a_monto(monto)])

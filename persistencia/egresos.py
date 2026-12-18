from .db import a_monto, filas, insertar, traducir_errores, ts


def listar(limite: int | None = None) -> list[dict]:
    sql = "SELECT * FROM egresos ORDER BY fecha_egreso DESC, id_egreso DESC" + (f" LIMIT {int(limite)}" if limite else "")
    return filas(sql)


def categorias() -> list[str]:
    return [f["categoria"] for f in filas("SELECT DISTINCT categoria FROM egresos ORDER BY categoria")]


def crear(registrado_por, concepto, categoria, monto, fecha, comprobante) -> int:
    with traducir_errores():
        return insertar(
            "INSERT INTO egresos (registrado_por, concepto, categoria, monto, fecha_egreso, comprobante_ref)"
            " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id_egreso",
            [registrado_por, concepto, categoria, a_monto(monto), ts(fecha), comprobante])

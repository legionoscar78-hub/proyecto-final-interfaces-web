"""Fondo acumulado y corte de caja (fórmulas de la sección 5.1 del planteamiento)."""
from datetime import date, datetime, time

from .db import a_monto, dinero, filas, insertar, traducir_errores, una


def fondo() -> dict:
    """Total histórico recaudado, total gastado y saldo neto disponible."""
    recaudado = dinero(una("SELECT COALESCE(SUM(monto_total_recibido), 0) AS t FROM pagos")["t"])
    gastado = dinero(una("SELECT COALESCE(SUM(monto), 0) AS t FROM egresos")["t"])
    return {"total_recaudado": recaudado, "total_gastado": gastado, "saldo_neto": recaudado - gastado}


def corte(inicio: date, fin: date) -> dict:
    """
    saldo inicial = ingresos previos a la fecha inicio - egresos previos;  flujo = ingresos - egresos del periodo;
    saldo final   = saldo inicial + flujo. El periodo es [inicio, fin] por DÍA (inclusive los dos extremos).
    """
    desde = datetime.combine(inicio, time.min)
    previos_i = una("SELECT COALESCE(SUM(monto_total_recibido), 0) AS t FROM pagos WHERE fecha_pago < %s", [desde])["t"]
    previos_e = una("SELECT COALESCE(SUM(monto), 0) AS t FROM egresos WHERE fecha_egreso < %s", [desde])["t"]
    ingresos = una("SELECT COALESCE(SUM(monto_total_recibido), 0) AS t FROM pagos WHERE fecha_pago::date BETWEEN %s AND %s",
                   [inicio, fin])["t"]
    egresos = una("SELECT COALESCE(SUM(monto), 0) AS t FROM egresos WHERE fecha_egreso::date BETWEEN %s AND %s",
                  [inicio, fin])["t"]
    saldo_inicial, total_i, total_e = dinero(previos_i) - dinero(previos_e), dinero(ingresos), dinero(egresos)
    return {"saldo_inicial": saldo_inicial, "total_ingresos": total_i, "total_egresos": total_e,
            "flujo_neto": total_i - total_e, "saldo_final": saldo_inicial + total_i - total_e}


def ingresos(inicio: date, fin: date) -> list[dict]:
    """Detalle por miembro, concepto y método de pago: una fila por cada abono aplicado a un cargo."""
    return filas(
        "SELECT p.id_pago, p.fecha_pago, u.numero_socio, u.nombre_completo, c.concepto, p.metodo_pago, p.referencia, d.monto_abonado"
        " FROM detalle_pagos d JOIN pagos p ON p.id_pago = d.id_pago JOIN cargos c ON c.id_cargo = d.id_cargo"
        " JOIN usuarios u ON u.id_usuario = p.id_usuario WHERE p.fecha_pago::date BETWEEN %s AND %s"
        " ORDER BY p.fecha_pago, p.id_pago, d.id_detalle", [inicio, fin])


def egresos(inicio: date, fin: date) -> list[dict]:
    return filas(
        "SELECT id_egreso, fecha_egreso, categoria, concepto, comprobante_ref, monto FROM egresos"
        " WHERE fecha_egreso::date BETWEEN %s AND %s ORDER BY fecha_egreso, id_egreso", [inicio, fin])


def guardar_corte(inicio: date, fin: date, generado_por: int, observaciones: str | None, c: dict) -> int:
    with traducir_errores():
        return insertar(
            "INSERT INTO cortes_caja (generado_por, fecha_inicio, fecha_fin, saldo_inicial, total_ingresos, total_egresos,"
            " flujo_neto, saldo_final, observaciones) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id_corte",
            [generado_por, inicio, fin, a_monto(c["saldo_inicial"]), a_monto(c["total_ingresos"]),
             a_monto(c["total_egresos"]), a_monto(c["flujo_neto"]), a_monto(c["saldo_final"]), observaciones])


def cortes_guardados(limite: int = 20) -> list[dict]:
    return filas(
        "SELECT c.*, u.nombre_completo AS generado_por_nombre FROM cortes_caja c JOIN usuarios u ON u.id_usuario = c.generado_por"
        f" ORDER BY c.fecha_generacion DESC, c.id_corte DESC LIMIT {int(limite)}")

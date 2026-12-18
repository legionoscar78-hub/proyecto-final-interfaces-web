from dominio.modelos import Actor
from persistencia import cargos, egresos, pagos, reportes

from .autorizacion import exigir_admin


def obtener(actor: Actor) -> dict:
    """Tablero del administrador: fondo acumulado (recaudado, gastado, saldo neto) y últimos movimientos."""
    exigir_admin(actor)
    return {**reportes.fondo(), "cargos_abiertos": cargos.total_abierto(),
            "ultimos_pagos": pagos.listar(limite=5), "ultimos_egresos": egresos.listar(limite=5)}

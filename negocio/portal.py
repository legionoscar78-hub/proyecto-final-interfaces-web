"""Portal del miembro: SOLO lectura y SIEMPRE de lo propio. El dueño sale del actor (la sesión), nunca de la URL."""
from decimal import Decimal

from dominio.excepciones import NoEncontradoError
from dominio.modelos import Actor
from persistencia import cargos, pagos

from .autorizacion import exigir_miembro


def estado_cuenta(actor: Actor) -> dict:
    exigir_miembro(actor)
    lista = cargos.de_usuario(actor.id_usuario)
    return {"cargos": lista,
            "total_cargado": sum((c["monto_total"] for c in lista), Decimal("0")),
            "total_pagado": sum((c["monto_pagado"] for c in lista), Decimal("0")),
            "saldo_pendiente": sum((c["saldo_pendiente"] for c in lista), Decimal("0"))}


def mis_pagos(actor: Actor) -> list[dict]:
    exigir_miembro(actor)
    return pagos.listar(id_usuario=actor.id_usuario)


def mi_recibo(actor: Actor, id_pago: int) -> tuple[dict, list[dict]]:
    """Un recibo ajeno es indistinguible de uno inexistente (404): no se revela que existe."""
    exigir_miembro(actor)
    pago = pagos.obtener(id_pago, id_usuario=actor.id_usuario)
    if pago is None:
        raise NoEncontradoError("El recibo no existe.")
    return pago, pagos.detalle(id_pago)

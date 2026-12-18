from datetime import datetime
from decimal import Decimal

from dominio.excepciones import NoEncontradoError, ReglaNegocioError
from dominio.modelos import METODOS_PAGO, Actor
from persistencia import cargos, pagos, usuarios
from persistencia.db import transaccion

from .autorizacion import exigir_admin

CENTAVOS = Decimal("0.01")


def listar(actor: Actor) -> list[dict]:
    exigir_admin(actor)
    return pagos.listar()


def cargos_abiertos(actor: Actor, id_usuario: int) -> list[dict]:
    exigir_admin(actor)
    miembro = usuarios.obtener_miembro(id_usuario)
    if miembro is None:
        raise NoEncontradoError("El miembro no existe.")
    return cargos.abiertos_de_usuario(id_usuario)


def _estatus(pagado: Decimal, total: Decimal) -> str:
    return "PENDIENTE" if pagado <= 0 else ("LIQUIDADO" if pagado >= total else "PARCIAL")


def registrar_pago(actor: Actor, id_usuario: int, metodo: str, referencia: str | None,
                   abonos: dict[int, Decimal], fecha: datetime | None = None) -> int:
    """
    Un recibo de ingreso de UN miembro, repartido en parcialidades sobre uno o varios de sus cargos: {id_cargo: monto}.
    Todo ocurre en UNA transacción (ACID): encabezado del pago + un detalle por abono + actualización de cada cargo.
    Si cualquier abono es inválido, no se guarda nada. Devuelve el folio (id_pago).
    """
    exigir_admin(actor)
    abonos = {i: m for i, m in abonos.items() if m and m != 0}
    if not abonos:
        raise ReglaNegocioError("Captura al menos un abono mayor a cero.")
    if metodo not in METODOS_PAGO:
        raise ReglaNegocioError("Método de pago no válido.")
    referencia = (referencia or "").strip() or None
    if referencia and len(referencia) > 80:
        raise ReglaNegocioError("La referencia admite máximo 80 caracteres.")
    if metodo == "TRANSFERENCIA" and not referencia:
        raise ReglaNegocioError("La transferencia requiere folio o referencia.")
    fecha = fecha or datetime.now().replace(microsecond=0)
    if fecha > datetime.now():
        raise ReglaNegocioError("La fecha del pago no puede ser futura.")

    with transaccion():
        miembro = usuarios.obtener_miembro(id_usuario)
        if miembro is None:
            raise NoEncontradoError("El miembro no existe.")
        if not miembro["activo"]:
            raise ReglaNegocioError("El miembro está dado de baja: reactívalo antes de registrarle pagos.")
        nuevos = {}
        for id_cargo, monto in sorted(abonos.items()):      # orden fijo: dos cobros simultáneos no se bloquean entre sí
            cargo = cargos.obtener(id_cargo, bloquear=True)  # FOR UPDATE: el saldo leído no cambia hasta confirmar
            if cargo is None or cargo["id_usuario"] != id_usuario:         # cargo inexistente o de OTRO miembro
                raise ReglaNegocioError("Uno de los cargos no corresponde al miembro seleccionado.")
            if monto < 0 or monto != monto.quantize(CENTAVOS):
                raise ReglaNegocioError(f"El abono a «{cargo['concepto']}» debe ser positivo con máximo 2 decimales.")
            if monto > cargo["saldo_pendiente"]:
                raise ReglaNegocioError(
                    f"El abono a «{cargo['concepto']}» (${monto}) excede su saldo pendiente (${cargo['saldo_pendiente']}).")
            nuevos[id_cargo] = (cargo, monto)
        total = sum((m for _, m in nuevos.values()), Decimal("0"))
        id_pago = pagos.crear_encabezado(id_usuario, actor.id_usuario, fecha, total, metodo, referencia)
        for id_cargo, (cargo, monto) in nuevos.items():
            pagos.crear_detalle(id_pago, id_cargo, monto)
            pagado = cargo["monto_pagado"] + monto
            cargos.aplicar_abono(id_cargo, pagado, cargo["monto_total"] - pagado, _estatus(pagado, cargo["monto_total"]))
        return id_pago


def obtener_recibo(actor: Actor, id_pago: int) -> tuple[dict, list[dict]]:
    """Recibo para el administrador (cualquiera)."""
    exigir_admin(actor)
    pago = pagos.obtener(id_pago)
    if pago is None:
        raise NoEncontradoError("El recibo no existe.")
    return pago, pagos.detalle(id_pago)

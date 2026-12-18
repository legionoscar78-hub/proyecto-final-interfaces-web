from datetime import datetime
from decimal import Decimal

from dominio.excepciones import ReglaNegocioError
from dominio.modelos import Actor
from persistencia import egresos
from persistencia.db import transaccion

from .autorizacion import exigir_admin


def listar(actor: Actor) -> list[dict]:
    exigir_admin(actor)
    return egresos.listar()


def categorias(actor: Actor) -> list[str]:
    exigir_admin(actor)
    return egresos.categorias()


def registrar(actor: Actor, concepto: str, categoria: str, monto: Decimal, fecha: datetime | None = None,
              comprobante: str | None = None) -> int:
    """Registra un gasto; al instante baja el fondo acumulado (el saldo se calcula siempre como recaudado - gastado)."""
    exigir_admin(actor)
    concepto, categoria = " ".join((concepto or "").split()), " ".join((categoria or "").split())
    comprobante = (comprobante or "").strip() or None
    if not concepto or len(concepto) > 150:
        raise ReglaNegocioError("El concepto es obligatorio (máximo 150 caracteres).")
    if not categoria or len(categoria) > 60:
        raise ReglaNegocioError("La categoría es obligatoria (máximo 60 caracteres).")
    if comprobante and len(comprobante) > 100:
        raise ReglaNegocioError("El comprobante admite máximo 100 caracteres.")
    if monto <= 0 or monto != monto.quantize(Decimal("0.01")):
        raise ReglaNegocioError("El monto debe ser mayor a cero, con máximo 2 decimales.")
    ahora = datetime.now().replace(microsecond=0)
    fecha = fecha or ahora
    if fecha > ahora:
        raise ReglaNegocioError("La fecha del egreso no puede ser futura.")
    with transaccion():
        return egresos.crear(actor.id_usuario, concepto, categoria, monto, fecha, comprobante)

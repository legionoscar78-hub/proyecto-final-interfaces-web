from datetime import date

from dominio.excepciones import ReglaNegocioError
from dominio.modelos import Actor
from persistencia import reportes
from persistencia.db import transaccion

from .autorizacion import exigir_admin


def _validar_rango(inicio: date, fin: date) -> None:
    if fin < inicio:
        raise ReglaNegocioError("La fecha fin no puede ser anterior a la fecha inicio.")
    if fin > date.today():
        raise ReglaNegocioError("La fecha fin no puede ser posterior a hoy.")


def consultar(actor: Actor, inicio: date, fin: date) -> dict:
    """Corte del rango [inicio, fin]: saldo inicial, ingresos y egresos con detalle, flujo neto y saldo final."""
    exigir_admin(actor)
    _validar_rango(inicio, fin)
    with transaccion():      # una sola lectura consistente de las tres consultas
        return {"inicio": inicio, "fin": fin, "resumen": reportes.corte(inicio, fin),
                "ingresos": reportes.ingresos(inicio, fin), "egresos": reportes.egresos(inicio, fin)}


def guardar(actor: Actor, inicio: date, fin: date, observaciones: str | None = None) -> int:
    """Guarda una instantánea inmutable del corte (auditoría de cierres). Devuelve el folio del corte."""
    exigir_admin(actor)
    _validar_rango(inicio, fin)
    observaciones = " ".join((observaciones or "").split()) or None
    if observaciones and len(observaciones) > 255:
        raise ReglaNegocioError("Las observaciones admiten máximo 255 caracteres.")
    with transaccion():
        return reportes.guardar_corte(inicio, fin, actor.id_usuario, observaciones, reportes.corte(inicio, fin))


def listar_guardados(actor: Actor) -> list[dict]:
    exigir_admin(actor)
    return reportes.cortes_guardados()

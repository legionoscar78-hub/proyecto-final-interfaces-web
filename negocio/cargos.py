from datetime import date
from decimal import Decimal

from dominio.excepciones import NoEncontradoError, ReglaNegocioError
from dominio.modelos import ESTATUS, Actor
from persistencia import cargos, usuarios

from .autorizacion import exigir_admin

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def listar(actor: Actor, estatus: str | None = None) -> list[dict]:
    exigir_admin(actor)
    return cargos.listar(estatus if estatus in ESTATUS else None)


def generar_cuotas_mensuales(actor: Actor, mes: int, anio: int, vencimiento: date | None = None) -> int:
    """Cuota del periodo para cada miembro activo. Repetir el periodo no duplica: devuelve cuántas se emitieron."""
    exigir_admin(actor)
    if not 1 <= mes <= 12 or not 2000 <= anio <= 2100:
        raise ReglaNegocioError("Mes o año no válidos.")
    hoy = date.today()
    if vencimiento and vencimiento < hoy:
        raise ReglaNegocioError("La fecha de vencimiento no puede ser anterior a hoy.")
    return cargos.generar_cuotas(mes, anio, f"Cuota Ordinaria {MESES[mes - 1]} {anio}", hoy, vencimiento)


def generar_extraordinario(actor: Actor, concepto: str, monto: Decimal, id_usuario: int | None = None,
                           vencimiento: date | None = None) -> int:
    """Cargo extraordinario para un miembro o para todo el padrón activo. Devuelve cuántos cargos creó."""
    exigir_admin(actor)
    concepto = " ".join((concepto or "").split())
    if not concepto or len(concepto) > 150:
        raise ReglaNegocioError("El concepto es obligatorio (máximo 150 caracteres).")
    if monto <= 0 or monto != monto.quantize(Decimal("0.01")):
        raise ReglaNegocioError("El monto debe ser mayor a cero, con máximo 2 decimales.")
    hoy = date.today()
    if vencimiento and vencimiento < hoy:
        raise ReglaNegocioError("La fecha de vencimiento no puede ser anterior a hoy.")
    if id_usuario is not None:
        miembro = usuarios.obtener_miembro(id_usuario)
        if miembro is None:
            raise NoEncontradoError("El miembro no existe.")
        if not miembro["activo"]:
            raise ReglaNegocioError("El miembro está dado de baja.")
    creados = cargos.crear_extraordinario(id_usuario, concepto, monto, hoy, vencimiento)
    if creados == 0:
        raise ReglaNegocioError("No hay miembros activos a quienes aplicar el cargo.")
    return creados

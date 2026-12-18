"""Constantes y tipos simples que usan todas las capas."""
from dataclasses import dataclass

ADMIN = "ADMIN"
MIEMBRO = "MIEMBRO"
METODOS_PAGO = ("EFECTIVO", "TRANSFERENCIA", "TARJETA")
ESTATUS = ("PENDIENTE", "PARCIAL", "LIQUIDADO")


@dataclass(frozen=True)
class Actor:
    """Quién realiza la operación. Es lo único de la sesión que cruza de la presentación al negocio."""
    id_usuario: int
    nombre_completo: str
    rol: str
    correo: str

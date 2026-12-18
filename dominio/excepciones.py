"""Errores de negocio compartidos por las tres capas."""


class ReglaNegocioError(Exception):
    """Una regla no se cumple. El mensaje está listo para mostrarse al usuario."""


class NoEncontradoError(Exception):
    """El recurso no existe, o no es del usuario que lo pide (se responde 404 en ambos casos: no se revela cuál)."""


class PermisoDenegadoError(Exception):
    """El rol del usuario no permite la operación (403)."""

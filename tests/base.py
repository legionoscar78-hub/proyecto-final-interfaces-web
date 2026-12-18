"""
Infraestructura de pruebas: crea una base PostgreSQL TEMPORAL (<DB_NAME>_pruebas) con las semillas, la borra al terminar
y aísla cada prueba en una transacción que se revierte. NUNCA toca la base real.
Requiere un PostgreSQL accesible con las variables DB_* (o .env) y permiso CREATEDB.
"""
import atexit
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from config.entorno import cargar_env, parametros_bd  # noqa: E402

cargar_env()
NOMBRE_BD = parametros_bd()["dbname"].removesuffix("_pruebas") + "_pruebas"
os.environ["DB_NAME"] = NOMBRE_BD
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"

import iniciar_bd  # noqa: E402

iniciar_bd.eliminar_base(NOMBRE_BD)
iniciar_bd.crear_base_si_falta(NOMBRE_BD)
iniciar_bd.crear_esquema(NOMBRE_BD)

import django  # noqa: E402

django.setup()

from django.db import connection, transaction  # noqa: E402
from django.test import Client  # noqa: E402

from negocio import autenticacion  # noqa: E402

ADMIN = "admin@asociacion.test"
CLAVE_ADMIN = "Admin#2026"
CLAVE_SOCIO = "Socio#2026"


@atexit.register
def _limpiar():
    connection.close()
    iniciar_bd.eliminar_base(NOMBRE_BD)


class PruebaConBD(unittest.TestCase):
    """Cada prueba corre dentro de una transacción que se revierte: las pruebas no se contaminan entre sí."""

    def setUp(self):
        self._tx = transaction.atomic()
        self._tx.__enter__()

    def tearDown(self):
        transaction.set_rollback(True)
        self._tx.__exit__(None, None, None)

    # ---- ayudas
    def cliente(self, correo=None, clave=None) -> Client:
        c = Client(HTTP_HOST="localhost")
        if correo:
            r = c.post("/ingresar/", {"correo": correo, "password": clave})
            assert r.status_code == 302, f"no se pudo iniciar sesión como {correo}"
        return c

    def admin(self) -> Client:
        return self.cliente(ADMIN, CLAVE_ADMIN)

    def socio(self, n: int) -> Client:
        return self.cliente(f"socio{n}@asociacion.test", CLAVE_SOCIO)

    def actor(self, correo, clave):
        return autenticacion.autenticar(correo, clave)

    def actor_admin(self):
        return self.actor(ADMIN, CLAVE_ADMIN)

    def actor_socio(self, n):
        return self.actor(f"socio{n}@asociacion.test", CLAVE_SOCIO)

    @staticmethod
    def uno(sql, params=()):
        """Primer valor de la primera fila (para verificar la BD directamente, sin pasar por las capas)."""
        with connection.cursor() as c:
            c.execute(sql, params or None)      # sin parámetros, el % de un LIKE no se interpreta como marcador
            fila = c.fetchone()
            return fila[0] if fila else None

    def viola_restriccion(self, sql, params=()):
        """True si la BD rechaza la sentencia (CHECK, UNIQUE o trigger). El intento se deshace en un savepoint."""
        from django.db import DatabaseError
        try:
            with transaction.atomic(), connection.cursor() as c:
                c.execute(sql, params)
            return False
        except DatabaseError:
            return True

    @staticmethod
    def html(r):
        return r.content.decode()

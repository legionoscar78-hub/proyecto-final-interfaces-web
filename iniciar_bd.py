"""
Crea la base de datos PostgreSQL desde los scripts SQL (esquema + semillas de prueba).
La conexión se toma de las variables DB_NAME, DB_USER, DB_PASSWORD, DB_HOST y DB_PORT (o del archivo .env).

    python iniciar_bd.py              # crea la base y las tablas (si ya existen, no las toca)
    python iniciar_bd.py --reiniciar  # borra las tablas y las crea de nuevo con los datos semilla
    python iniciar_bd.py --sin-datos  # solo las tablas, sin semillas (producción)
"""
import sys
from pathlib import Path

import psycopg
from psycopg import sql

from config.entorno import cargar_env, parametros_bd

RAIZ = Path(__file__).resolve().parent
SQL = RAIZ / "base_de_datos"


def _conectar(nombre: str | None = None, **opciones) -> psycopg.Connection:
    return psycopg.connect(**parametros_bd(nombre), **opciones)


def crear_base_si_falta(nombre: str) -> bool:
    """Crea la base de datos vacía si no existe (se conecta a la base 'postgres'). Devuelve True si la creó."""
    with _conectar("postgres", autocommit=True) as con:
        if con.execute("SELECT 1 FROM pg_database WHERE datname = %s", [nombre]).fetchone():
            return False
        con.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8' TEMPLATE template0").format(sql.Identifier(nombre)))
        return True


def eliminar_base(nombre: str) -> None:
    with _conectar("postgres", autocommit=True) as con:
        con.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(nombre)))


def tiene_esquema(nombre: str) -> bool:
    with _conectar(nombre) as con:
        return con.execute("SELECT to_regclass('public.usuarios') IS NOT NULL").fetchone()[0]


def crear_esquema(nombre: str, con_semillas: bool = True, reiniciar: bool = False) -> None:
    """Aplica esquema.sql (y semillas.sql) en UNA transacción: o queda todo o no queda nada."""
    with _conectar(nombre) as con:                   # el contexto confirma al salir bien y revierte si algo falla
        if reiniciar:
            con.execute("DROP SCHEMA public CASCADE")
            con.execute("CREATE SCHEMA public")
        con.execute((SQL / "esquema.sql").read_text(encoding="utf-8"))
        if con_semillas:
            con.execute((SQL / "semillas.sql").read_text(encoding="utf-8"))


if __name__ == "__main__":
    cargar_env()
    nombre = parametros_bd()["dbname"]
    reiniciar, con_semillas = "--reiniciar" in sys.argv, "--sin-datos" not in sys.argv
    try:
        if crear_base_si_falta(nombre):
            print(f"Base de datos '{nombre}' creada.")
        if tiene_esquema(nombre) and not reiniciar:
            print(f"'{nombre}' ya tiene las tablas; no se modificó (usa --reiniciar para recrearlas).")
        else:
            crear_esquema(nombre, con_semillas, reiniciar)
            print(f"Tablas creadas en '{nombre}'" + (" con datos de prueba." if con_semillas else " (sin datos)."))
    except psycopg.OperationalError as error:
        sys.exit(f"No se pudo conectar a PostgreSQL: {error}\nRevisa DB_HOST, DB_PORT, DB_USER y DB_PASSWORD (archivo .env).")

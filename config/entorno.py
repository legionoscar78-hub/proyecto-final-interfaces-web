"""Lector mínimo de un archivo .env (KEY=VALOR) para no depender de librerías extra. Las variables ya definidas en el
entorno tienen prioridad sobre el archivo."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def cargar_env(ruta: Path | None = None) -> None:
    ruta = ruta or RAIZ / ".env"
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        os.environ.setdefault(clave.strip(), valor.strip().strip("\"'"))


def parametros_bd(nombre: str | None = None) -> dict:
    """Parámetros de conexión a PostgreSQL (los mismos para Django y para iniciar_bd.py)."""
    return {
        "dbname": nombre or os.environ.get("DB_NAME", "control_asociacion"),
        "user": os.environ.get("DB_USER", "postgres"),
        "password": os.environ.get("DB_PASSWORD", ""),
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "port": os.environ.get("DB_PORT", "5432"),
    }

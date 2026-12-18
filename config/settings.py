"""Configuración de Django (versión simplificada: PostgreSQL, sesión en cookie firmada, sin apps de Django que no se usan)."""
import os
from pathlib import Path

from .entorno import cargar_env, parametros_bd

cargar_env()          # lee .env (si existe) antes de consultar las variables de entorno

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() in {"1", "true", "si", "yes"}
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "insegura-solo-para-desarrollo")
if not DEBUG and SECRET_KEY.startswith("insegura"):
    raise RuntimeError("Define DJANGO_SECRET_KEY antes de ejecutar con DJANGO_DEBUG=False.")
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if h]

SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"   # sin tabla de sesiones
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 8
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "django.contrib.messages",
    "presentacion",   # CAPA 1 (templates, static, tags). "negocio", "persistencia" y "dominio" son paquetes Python puros.
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "presentacion.middleware.TraduccionErroresMiddleware",   # errores de negocio -> 403 / 404
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request",
                                        "django.contrib.messages.context_processors.messages",
                                        "presentacion.contexto.actor"]},
}]

_bd = parametros_bd()
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": _bd["dbname"], "USER": _bd["user"], "PASSWORD": _bd["password"], "HOST": _bd["host"], "PORT": _bd["port"],
}}

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = False          # fechas en hora local de la asociación (TIMESTAMP sin zona horaria en la BD)
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

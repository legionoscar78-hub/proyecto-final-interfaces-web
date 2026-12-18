"""Traduce los errores de negocio a respuestas HTTP: así las vistas no repiten el try/except."""
from django.views.defaults import page_not_found, permission_denied

from dominio.excepciones import NoEncontradoError, PermisoDenegadoError


class TraduccionErroresMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, PermisoDenegadoError):
            return permission_denied(request, exception)   # 403
        if isinstance(exception, NoEncontradoError):
            return page_not_found(request, exception)      # 404
        return None

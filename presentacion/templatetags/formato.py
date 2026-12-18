from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def moneda(valor):
    """1234.5 -> $1,234.50"""
    return f"${Decimal(valor or 0):,.2f}"


@register.filter
def etiqueta(valor):
    return str(valor or "").replace("_", " ").capitalize()

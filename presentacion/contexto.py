def actor(request):
    """Pone al usuario autenticado (si lo hay) disponible en todos los templates."""
    return {"actor": getattr(request, "actor", None)}

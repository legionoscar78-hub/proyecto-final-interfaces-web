"""Portal del miembro: solo lectura. El servicio decide el dueño de los datos a partir de la sesión, nunca de la URL."""
from django.shortcuts import render

from negocio import portal as portal_svc
from presentacion.permisos import solo_miembro


@solo_miembro
def estado_cuenta(request):
    return render(request, "portal/estado_cuenta.html", portal_svc.estado_cuenta(request.actor))


@solo_miembro
def pagos(request):
    return render(request, "portal/pagos.html", {"pagos": portal_svc.mis_pagos(request.actor)})


@solo_miembro
def recibo(request, id_pago):
    pago, detalle = portal_svc.mi_recibo(request.actor, id_pago)     # ajeno o inexistente -> 404
    return render(request, "recibo.html", {"pago": pago, "detalle": detalle, "volver": "portal:pagos"})

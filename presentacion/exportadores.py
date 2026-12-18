"""Exportación del corte de caja: CSV (Excel) y PDF."""
import csv
from datetime import datetime
from io import BytesIO

from django.http import HttpResponse


def _nombre(corte, extension):
    return f'attachment; filename="corte_caja_{corte["inicio"]}_{corte["fin"]}.{extension}"'


def corte_a_csv(corte: dict) -> HttpResponse:
    """CSV con BOM UTF-8 para que Excel muestre bien los acentos."""
    r = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    r["Content-Disposition"] = _nombre(corte, "csv")
    c, w = corte["resumen"], csv.writer(r)
    w.writerow(["CORTE DE CAJA", f"{corte['inicio']} a {corte['fin']}"])
    for etiqueta, clave in [("Saldo inicial", "saldo_inicial"), ("Total ingresos", "total_ingresos"), ("Total egresos", "total_egresos"),
                            ("Flujo neto", "flujo_neto"), ("Saldo final", "saldo_final")]:
        w.writerow([etiqueta, c[clave]])
    w.writerow([])
    w.writerow(["INGRESOS DEL PERIODO"])
    w.writerow(["Recibo", "Fecha", "Socio", "Miembro", "Concepto", "Método", "Referencia", "Monto"])
    for i in corte["ingresos"]:
        w.writerow([i["id_pago"], i["fecha_pago"], i["numero_socio"], i["nombre_completo"], i["concepto"], i["metodo_pago"],
                    i["referencia"] or "", i["monto_abonado"]])
    w.writerow([])
    w.writerow(["EGRESOS DEL PERIODO"])
    w.writerow(["Folio", "Fecha", "Categoría", "Concepto", "Comprobante", "Monto"])
    for e in corte["egresos"]:
        w.writerow([e["id_egreso"], e["fecha_egreso"], e["categoria"], e["concepto"], e["comprobante_ref"] or "", e["monto"]])
    return r


def corte_a_pdf(corte: dict) -> HttpResponse:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    estilos = getSampleStyleSheet()
    celda = ParagraphStyle("celda", parent=estilos["BodyText"], fontSize=8, leading=10)
    cabecera = ParagraphStyle("cabecera", parent=celda, textColor=colors.white, fontName="Helvetica-Bold")
    dinero = lambda v: f"${v:,.2f}"   # noqa: E731

    def tabla(encabezados, filas, anchos):
        datos = [[Paragraph(h, cabecera) for h in encabezados]] + [[Paragraph(str(v), celda) for v in f] for f in filas]
        t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#27272a")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f4f5")]),
                               ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#d4d4d8")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    c, buffer = corte["resumen"], BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm,
                            bottomMargin=1.5 * cm, title=f"Corte de caja {corte['inicio']} a {corte['fin']}")
    flujo = [Paragraph("Corte de caja", estilos["Title"]),
             Paragraph(f"Periodo: {corte['inicio']:%d/%m/%Y} al {corte['fin']:%d/%m/%Y}", estilos["Normal"]), Spacer(1, .4 * cm),
             tabla(["Saldo inicial", "Ingresos", "Egresos", "Flujo neto", "Saldo final"],
                   [[dinero(c["saldo_inicial"]), dinero(c["total_ingresos"]), dinero(c["total_egresos"]), dinero(c["flujo_neto"]),
                     dinero(c["saldo_final"])]], [5.2] * 5),
             Spacer(1, .6 * cm), Paragraph("Ingresos del periodo", estilos["Heading2"])]
    flujo.append(tabla(["Recibo", "Fecha", "Miembro", "Concepto", "Método", "Referencia", "Monto"],
                       [(f"#{i['id_pago']}", f"{i['fecha_pago']:%d/%m/%Y %H:%M}", f"{i['numero_socio']} · {i['nombre_completo']}", i["concepto"],
                         i["metodo_pago"], i["referencia"] or "—", dinero(i["monto_abonado"])) for i in corte["ingresos"]],
                       [1.6, 3.2, 5.6, 6.4, 2.8, 3.2, 3.0]) if corte["ingresos"] else Paragraph("Sin ingresos en el periodo.", celda))
    flujo += [Spacer(1, .5 * cm), Paragraph("Egresos del periodo", estilos["Heading2"])]
    flujo.append(tabla(["Folio", "Fecha", "Categoría", "Concepto", "Comprobante", "Monto"],
                       [(f"#{e['id_egreso']}", f"{e['fecha_egreso']:%d/%m/%Y %H:%M}", e["categoria"], e["concepto"],
                         e["comprobante_ref"] or "—", dinero(e["monto"])) for e in corte["egresos"]],
                       [1.6, 3.2, 4.4, 9.0, 4.4, 3.2]) if corte["egresos"] else Paragraph("Sin egresos en el periodo.", celda))
    flujo += [Spacer(1, .6 * cm), Paragraph(f"Generado el {datetime.now():%d/%m/%Y %H:%M}", celda)]
    doc.build(flujo)
    r = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    r["Content-Disposition"] = _nombre(corte, "pdf")
    return r

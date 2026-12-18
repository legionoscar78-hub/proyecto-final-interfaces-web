"""
MATRIZ DE PRUEBAS DE SEGURIDAD Y CUADRE FINANCIERO (Entregable 3 del planteamiento).

    python -m unittest tests.test_matriz -v

Los identificadores (SEG-xx, PAR-xx, EGR-xx, COR-xx...) son los de docs/Matriz_de_Pruebas.md.
  (a) SEG: bloqueo de acceso cruzado entre miembros          (b) PAR: liquidación en múltiples parcialidades
  (c) EGR: descuento de egresos sobre el fondo acumulado     (d) COR: cuadre exacto del corte en un rango de fechas
"""
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal as D

from tests.base import ADMIN, CLAVE_ADMIN, CLAVE_SOCIO, PruebaConBD

from django.test import Client

from dominio.excepciones import NoEncontradoError, PermisoDenegadoError, ReglaNegocioError
from negocio import cargos, cortes, egresos, miembros, pagos, portal, tablero


def cargo_id(concepto, socio):
    return PruebaConBD.uno(
        "SELECT id_cargo FROM cargos c JOIN usuarios u USING (id_usuario) WHERE c.concepto = %s AND u.numero_socio = %s",
        [concepto, socio])


# Datos semilla: ids de usuario  1 admin · 2 Ana (S-0001) · 3 Bruno (S-0002) · 4 Carla (S-0003) · 5 Diego (S-0004) · 6 Elena (S-0005, baja)

class SeguridadTest(PruebaConBD):
    URLS_ADMIN = ["/panel/", "/panel/miembros/", "/panel/miembros/nuevo/", "/panel/miembros/2/editar/", "/panel/cargos/",
                  "/panel/cargos/cuotas/", "/panel/cargos/extraordinario/", "/panel/pagos/", "/panel/pagos/nuevo/",
                  "/panel/pagos/1/", "/panel/egresos/", "/panel/egresos/nuevo/", "/panel/cortes/",
                  "/panel/cortes/?fecha_inicio=2026-02-01&fecha_fin=2026-03-31&formato=pdf"]

    def test_SEG01_anonimo_es_enviado_al_login(self):
        c = self.cliente()
        for url in self.URLS_ADMIN + ["/portal/", "/portal/pagos/", "/portal/pagos/1/", "/cuenta/password/"]:
            r = c.get(url)
            self.assertEqual((r.status_code, r["Location"]), (302, "/ingresar/"), url)

    def test_SEG02_un_miembro_no_entra_a_ninguna_pantalla_de_administracion(self):
        c = self.socio(1)
        for url in self.URLS_ADMIN:
            self.assertEqual(c.get(url).status_code, 403, url)

    def test_SEG03_un_miembro_no_puede_crear_ni_editar_registros_financieros(self):
        c = self.socio(1)
        tablas = ("cargos", "pagos", "detalle_pagos", "egresos", "usuarios", "cortes_caja")
        antes = {t: self.uno(f"SELECT COUNT(*) FROM {t}") for t in tablas}
        hash_antes = self.uno("SELECT password_hash FROM usuarios WHERE id_usuario = 2")
        envios = [("/panel/egresos/nuevo/", {"concepto": "X", "categoria": "Y", "monto": "10"}),
                  ("/panel/cargos/cuotas/", {"mes": 4, "anio": 2026}),
                  ("/panel/cargos/extraordinario/", {"concepto": "X", "monto": "10"}),
                  ("/panel/pagos/nuevo/?miembro=2", {"metodo_pago": "EFECTIVO", "abono_1": "1"}),
                  ("/panel/miembros/nuevo/", {"numero_socio": "S-9", "nombre_completo": "X", "correo": "x@x.test",
                                              "cuota_mensual_base": "1", "password": "Clave#1234"}),
                  ("/panel/miembros/2/editar/", {"numero_socio": "S-0001", "nombre_completo": "X", "correo": "a@x.test",
                                                 "cuota_mensual_base": "0", "nueva_password": "Hackeada#1"}),
                  ("/panel/cortes/guardar/", {"fecha_inicio": "2026-02-01", "fecha_fin": "2026-03-31"})]
        for url, datos in envios:
            self.assertEqual(c.post(url, datos).status_code, 403, url)
        self.assertEqual(antes, {t: self.uno(f"SELECT COUNT(*) FROM {t}") for t in tablas})
        self.assertEqual(hash_antes, self.uno("SELECT password_hash FROM usuarios WHERE id_usuario = 2"))

    def test_SEG04_un_miembro_no_ve_el_recibo_de_otro_miembro_IDOR(self):
        ana, bruno = self.socio(1), self.socio(2)
        id_ana = self.uno("SELECT id_pago FROM pagos WHERE id_usuario = 2 LIMIT 1")
        id_bruno = self.uno("SELECT id_pago FROM pagos WHERE id_usuario = 3 LIMIT 1")
        self.assertEqual(ana.get(f"/portal/pagos/{id_ana}/").status_code, 200)
        self.assertEqual(ana.get(f"/portal/pagos/{id_bruno}/").status_code, 404)          # ajeno
        self.assertEqual(bruno.get(f"/portal/pagos/{id_ana}/").status_code, 404)
        self.assertEqual(ana.get("/portal/pagos/999999/").status_code, 404)               # inexistente: misma respuesta que ajeno
        for i in range(1, self.uno("SELECT COUNT(*) FROM pagos") + 1):                    # barrido de TODOS los folios
            esperado = 200 if self.uno("SELECT id_usuario FROM pagos WHERE id_pago = %s", [i]) == 2 else 404
            self.assertEqual(ana.get(f"/portal/pagos/{i}/").status_code, esperado, f"folio {i}")

    def test_SEG05_las_pantallas_del_portal_solo_muestran_datos_propios(self):
        t = self.html(self.socio(1).get("/portal/"))
        self.assertIn("Cuota Ordinaria Marzo 2026", t)
        self.assertNotIn("Multa por inasistencia", t)                                      # cargo de Carla
        for ajeno in ("Bruno", "Carla", "Diego"):
            self.assertNotIn(ajeno, t)
        propios = self.uno("SELECT COUNT(*) FROM pagos WHERE id_usuario = 2")
        import re
        self.assertEqual(len(re.findall(r"/portal/pagos/\d+/", self.html(self.socio(1).get("/portal/pagos/")))), propios)
        esperado = D(str(self.uno("SELECT SUM(saldo_pendiente) FROM cargos WHERE id_usuario = 2"))).quantize(D("0.01"))
        self.assertEqual(portal.estado_cuenta(self.actor_socio(1))["saldo_pendiente"], esperado)

    def test_SEG06_cada_servicio_vuelve_a_exigir_el_rol(self):
        miembro, adm = self.actor_socio(1), self.actor_admin()
        llamadas = [lambda: pagos.listar(miembro), lambda: egresos.listar(miembro), lambda: tablero.obtener(miembro),
                    lambda: cortes.consultar(miembro, date(2026, 2, 1), date(2026, 3, 31)), lambda: miembros.listar(miembro),
                    lambda: cargos.listar(miembro), lambda: pagos.registrar_pago(miembro, 2, "EFECTIVO", None, {1: D(1)}),
                    lambda: egresos.registrar(miembro, "X", "Y", D(1))]
        for llamada in llamadas:
            with self.assertRaises(PermisoDenegadoError):
                llamada()
        with self.assertRaises(PermisoDenegadoError):                                      # el admin tampoco usa el portal
            portal.estado_cuenta(adm)
        with self.assertRaises(NoEncontradoError):                                         # ni a nivel de servicio se pide un recibo ajeno
            portal.mi_recibo(miembro, self.uno("SELECT id_pago FROM pagos WHERE id_usuario = 3 LIMIT 1"))

    def test_SEG07_el_administrador_no_usa_el_portal_de_miembros(self):
        a = self.admin()
        self.assertEqual(a.get("/portal/").status_code, 403)
        self.assertEqual(a.get("/portal/pagos/1/").status_code, 403)

    def test_SEG08_contrasenas_con_bcrypt_y_mensaje_de_login_generico(self):
        self.assertEqual(self.uno("SELECT COUNT(*) FROM usuarios WHERE password_hash NOT LIKE '$2%'"), 0)
        self.assertEqual(self.uno("SELECT COUNT(*) FROM usuarios WHERE password_hash LIKE %s", ["%Socio#2026%"]), 0)
        for correo, clave in [(ADMIN, "mala"), ("noexiste@x.test", "mala"), ("socio5@asociacion.test", CLAVE_SOCIO)]:   # mala / inexistente / de baja
            r = self.cliente().post("/ingresar/", {"correo": correo, "password": clave})
            self.assertEqual(r.status_code, 200)
            self.assertIn("Correo o contraseña incorrectos.", self.html(r), correo)
        self.assertTrue(self.viola_restriccion("UPDATE usuarios SET password_hash = 'texto-plano' WHERE id_usuario = 2"))

    def test_SEG09_baja_del_miembro_invalida_su_sesion_abierta(self):
        c = self.socio(2)
        self.assertEqual(c.get("/portal/").status_code, 200)
        miembros.editar(self.actor_admin(), 3, "S-0002", "Bruno Cárdenas López", "socio2@asociacion.test", D("500"), False)
        r = c.get("/portal/")
        self.assertEqual((r.status_code, r["Location"]), (302, "/ingresar/"))
        self.assertIsNone(self.actor("socio2@asociacion.test", CLAVE_SOCIO))

    def test_SEG10_csrf_exigido_en_los_formularios(self):
        c = Client(HTTP_HOST="localhost", enforce_csrf_checks=True)
        token = c.get("/ingresar/").cookies["csrftoken"].value
        self.assertEqual(c.post("/ingresar/", {"correo": ADMIN, "password": CLAVE_ADMIN, "csrfmiddlewaretoken": token}).status_code, 302)
        self.assertEqual(c.post("/panel/egresos/nuevo/", {"concepto": "X", "categoria": "Y", "monto": "10"}).status_code, 403)
        self.assertEqual(c.post("/salir/").status_code, 403)

    def test_SEG11_la_base_de_datos_protege_el_historial(self):
        for sql in ("UPDATE pagos SET monto_total_recibido = 1 WHERE id_pago = 1", "DELETE FROM pagos WHERE id_pago = 1",
                    "UPDATE detalle_pagos SET monto_abonado = 1 WHERE id_detalle = 1", "DELETE FROM detalle_pagos WHERE id_detalle = 1",
                    "DELETE FROM cortes_caja", "UPDATE cortes_caja SET total_ingresos = 0"):
            self.assertTrue(self.viola_restriccion(sql), sql)

    def test_SEG12_la_base_exige_roles_correctos_en_pagos_y_egresos(self):
        self.assertTrue(self.viola_restriccion(          # un MIEMBRO no puede figurar como quien registra el pago
            "INSERT INTO pagos (id_usuario, registrado_por, fecha_pago, monto_total_recibido, metodo_pago) VALUES (2, 3, '2026-05-01 10:00:00', 1, 'EFECTIVO')"))
        self.assertTrue(self.viola_restriccion(          # ni un egreso
            "INSERT INTO egresos (registrado_por, concepto, categoria, monto, fecha_egreso) VALUES (2, 'X', 'Y', 1, '2026-05-01 10:00:00')"))
        self.assertTrue(self.viola_restriccion(          # un abono solo se aplica a cargos del mismo miembro que paga
            "INSERT INTO detalle_pagos (id_pago, id_cargo, monto_abonado) VALUES (1, (SELECT id_cargo FROM cargos WHERE id_usuario = 3 LIMIT 1), 1)"))


class ParcialidadesTest(PruebaConBD):
    def setUp(self):
        super().setUp()
        self.adm = self.actor_admin()
        cargos.generar_extraordinario(self.adm, "Reparación del techo", D("1000.00"), id_usuario=5)   # Diego (S-0004)
        self.id_cargo = cargo_id("Reparación del techo", "S-0004")

    def cargo(self):
        return self.uno("SELECT estatus || '|' || trim_scale(monto_pagado) || '|' || trim_scale(saldo_pendiente) FROM cargos WHERE id_cargo = %s", [self.id_cargo])

    def test_PAR01_cargo_nuevo_nace_pendiente(self):
        self.assertEqual(self.cargo(), "PENDIENTE|0|1000")

    def test_PAR02_liquidacion_en_tres_parcialidades(self):
        pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("300.00")})
        self.assertEqual(self.cargo(), "PARCIAL|300|700")
        pagos.registrar_pago(self.adm, 5, "TRANSFERENCIA", "SPEI-1", {self.id_cargo: D("500.00")})
        self.assertEqual(self.cargo(), "PARCIAL|800|200")
        pagos.registrar_pago(self.adm, 5, "TARJETA", None, {self.id_cargo: D("200.00")})
        self.assertEqual(self.cargo(), "LIQUIDADO|1000|0")
        self.assertEqual(self.uno("SELECT COUNT(*) FROM detalle_pagos WHERE id_cargo = %s", [self.id_cargo]), 3)
        self.assertEqual(self.uno("SELECT SUM(monto_abonado) FROM detalle_pagos WHERE id_cargo = %s", [self.id_cargo]), 1000)

    def test_PAR03_un_abono_no_puede_exceder_el_saldo_insoluto(self):
        pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("900.00")})
        n_pagos = self.uno("SELECT COUNT(*) FROM pagos")
        with self.assertRaisesRegex(ReglaNegocioError, "excede su saldo pendiente"):
            pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("100.01")})
        self.assertEqual(self.cargo(), "PARCIAL|900|100")
        self.assertEqual(self.uno("SELECT COUNT(*) FROM pagos"), n_pagos)

    def test_PAR04_un_cargo_liquidado_ya_no_acepta_abonos(self):
        pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("1000.00")})
        self.assertEqual(self.cargo(), "LIQUIDADO|1000|0")
        with self.assertRaises(ReglaNegocioError):
            pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("0.01")})
        self.assertNotIn(self.id_cargo, [c["id_cargo"] for c in pagos.cargos_abiertos(self.adm, 5)])

    def test_PAR05_un_recibo_puede_abonar_a_varios_cargos_y_cuadra(self):
        id_mar = cargo_id("Cuota Ordinaria Marzo 2026", "S-0004")                      # Diego debe 500 de marzo
        folio = pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("250.50"), id_mar: D("249.50")})
        self.assertEqual(self.uno("SELECT monto_total_recibido FROM pagos WHERE id_pago = %s", [folio]), 500)
        self.assertEqual(self.uno("SELECT SUM(monto_abonado) FROM detalle_pagos WHERE id_pago = %s", [folio]), 500)
        self.assertEqual(self.uno("SELECT COUNT(*) FROM detalle_pagos WHERE id_pago = %s", [folio]), 2)

    def test_PAR06_atomicidad_si_un_abono_es_invalido_no_se_guarda_nada(self):
        id_mar = cargo_id("Cuota Ordinaria Marzo 2026", "S-0004")
        antes = (self.uno("SELECT COUNT(*) FROM pagos"), self.uno("SELECT COUNT(*) FROM detalle_pagos"), self.cargo())
        with self.assertRaises(ReglaNegocioError):
            pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("100.00"), id_mar: D("9999.00")})
        self.assertEqual(antes, (self.uno("SELECT COUNT(*) FROM pagos"), self.uno("SELECT COUNT(*) FROM detalle_pagos"), self.cargo()))

    def test_PAR07_trazabilidad_cada_abono_guarda_fecha_monto_metodo_y_referencia(self):
        folio = pagos.registrar_pago(self.adm, 5, "TRANSFERENCIA", "SPEI-777", {self.id_cargo: D("123.45")})
        pago, detalle = pagos.obtener_recibo(self.adm, folio)
        self.assertEqual((pago["metodo_pago"], pago["referencia"], pago["monto_total_recibido"]), ("TRANSFERENCIA", "SPEI-777", D("123.45")))
        self.assertLess(abs(datetime.now() - pago["fecha_pago"]), timedelta(minutes=1))
        self.assertEqual(pago["registrado_por_nombre"], "Administrador General")
        self.assertEqual(detalle[0]["monto_abonado"], D("123.45"))

    def test_PAR08_centavos_exactos_sin_error_de_redondeo(self):
        for monto in ("100.10", "200.20", "300.30"):
            pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D(monto)})
        self.assertEqual(self.cargo(), "PARCIAL|600.6|399.4")
        pagos.registrar_pago(self.adm, 5, "EFECTIVO", None, {self.id_cargo: D("399.40")})
        self.assertEqual(self.cargo(), "LIQUIDADO|1000|0")

    def test_PAR09_validaciones_del_recibo(self):
        otro = cargo_id("Cuota Ordinaria Marzo 2026", "S-0001")                        # cargo de Ana, no de Diego
        casos = [("TRANSFERENCIA", None, {self.id_cargo: D("10")}, "requiere folio"),
                 ("CHEQUE", None, {self.id_cargo: D("10")}, "Método de pago"),
                 ("EFECTIVO", None, {}, "al menos un abono"),
                 ("EFECTIVO", None, {self.id_cargo: D("10.005")}, "2 decimales"),
                 ("EFECTIVO", None, {self.id_cargo: D("-5")}, "positivo"),
                 ("EFECTIVO", None, {otro: D("10")}, "no corresponde al miembro")]
        for metodo, ref, ab, texto in casos:
            with self.subTest(texto=texto), self.assertRaisesRegex(ReglaNegocioError, texto):
                pagos.registrar_pago(self.adm, 5, metodo, ref, ab)

    def test_PAR10_pago_desde_la_web_con_parcialidades_en_dos_cargos(self):
        c, id_mar = self.admin(), cargo_id("Cuota Ordinaria Marzo 2026", "S-0004")
        r = c.post("/panel/pagos/nuevo/?miembro=5", {"metodo_pago": "EFECTIVO", "referencia": "",
                                                       f"abono_{self.id_cargo}": "400", f"abono_{id_mar}": "100.50"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.cargo(), "PARCIAL|400|600")
        self.assertEqual(self.uno("SELECT estatus FROM cargos WHERE id_cargo = %s", [id_mar]), "PARCIAL")
        self.assertIn("Cuota Ordinaria Marzo 2026", self.html(c.get(r["Location"])))

    def test_PAR11_cargo_ajeno_inyectado_en_el_post_se_ignora(self):
        ajeno = cargo_id("Cuota Ordinaria Marzo 2026", "S-0001")                       # el formulario de Diego solo tiene campos de Diego
        antes = self.uno("SELECT saldo_pendiente FROM cargos WHERE id_cargo = %s", [ajeno])
        r = self.admin().post("/panel/pagos/nuevo/?miembro=5", {"metodo_pago": "EFECTIVO", f"abono_{ajeno}": "100"})
        self.assertEqual(r.status_code, 200)                                           # sin abonos válidos: vuelve al formulario con error
        self.assertEqual(self.uno("SELECT saldo_pendiente FROM cargos WHERE id_cargo = %s", [ajeno]), antes)

    def test_PAR12_la_base_impide_pagar_de_mas_aunque_falle_la_aplicacion(self):
        self.assertTrue(self.viola_restriccion(
            "UPDATE cargos SET monto_pagado = monto_total + 1, saldo_pendiente = 0, estatus = 'LIQUIDADO' WHERE id_cargo = %s", [self.id_cargo]))
        self.assertTrue(self.viola_restriccion("UPDATE cargos SET estatus = 'LIQUIDADO' WHERE id_cargo = %s", [self.id_cargo]))   # estatus incoherente


class EgresosTest(PruebaConBD):
    def test_EGR01_el_egreso_descuenta_del_fondo_acumulado(self):
        adm = self.actor_admin()
        antes = tablero.obtener(adm)
        self.assertEqual((antes["total_recaudado"], antes["total_gastado"], antes["saldo_neto"]), (D("5400.00"), D("2930.50"), D("2469.50")))
        egresos.registrar(adm, "Compra de sillas", "Mobiliario", D("500.25"), comprobante="FAC-9")
        despues = tablero.obtener(adm)
        self.assertEqual(despues["total_gastado"], D("3430.75"))
        self.assertEqual(despues["saldo_neto"], D("1969.25"))
        self.assertEqual(despues["total_recaudado"], antes["total_recaudado"])               # los ingresos no cambian
        self.assertEqual(despues["total_recaudado"] - despues["total_gastado"], despues["saldo_neto"])

    def test_EGR02_el_egreso_se_ve_en_el_tablero_y_se_registra_desde_la_web(self):
        c = self.admin()
        r = c.post("/panel/egresos/nuevo/", {"concepto": "Compra de sillas", "categoria": "Mobiliario", "monto": "500.25", "comprobante_ref": "FAC-9"})
        self.assertEqual(r.status_code, 302)
        t = self.html(c.get("/panel/"))
        self.assertIn("$3,430.75", t)
        self.assertIn("$1,969.25", t)
        self.assertIn("FAC-9", self.html(c.get("/panel/egresos/")))

    def test_EGR03_validaciones(self):
        adm = self.actor_admin()
        for args, texto in [(("", "Cat", D("10")), "concepto"), (("X", "", D("10")), "categoría"), (("X", "Cat", D("0")), "mayor a cero"),
                            (("X", "Cat", D("-5")), "mayor a cero"), (("X", "Cat", D("1.999")), "decimales")]:
            with self.subTest(texto=texto), self.assertRaisesRegex(ReglaNegocioError, texto):
                egresos.registrar(adm, *args)
        with self.assertRaisesRegex(ReglaNegocioError, "futura"):
            egresos.registrar(adm, "X", "Cat", D("10"), fecha=datetime.now() + timedelta(days=2))
        self.assertEqual(tablero.obtener(adm)["total_gastado"], D("2930.50"))

    def test_EGR04_un_miembro_no_puede_registrar_egresos(self):
        with self.assertRaises(PermisoDenegadoError):
            egresos.registrar(self.actor_socio(1), "X", "Y", D("1"))
        self.assertEqual(self.socio(1).post("/panel/egresos/nuevo/", {"concepto": "X", "categoria": "Y", "monto": "1"}).status_code, 403)


class CorteTest(PruebaConBD):
    FEB, MAR = date(2026, 2, 1), date(2026, 3, 31)

    def test_COR01_cuadre_del_corte_febrero_marzo(self):
        r = cortes.consultar(self.actor_admin(), self.FEB, self.MAR)["resumen"]
        self.assertEqual((r["saldo_inicial"], r["total_ingresos"], r["total_egresos"], r["flujo_neto"], r["saldo_final"]),
                         (D("1050.00"), D("3150.00"), D("1730.50"), D("1419.50"), D("2469.50")))

    def test_COR02_formula_saldo_final_y_coincidencia_con_el_fondo(self):
        c = cortes.consultar(self.actor_admin(), self.FEB, self.MAR)["resumen"]
        self.assertEqual(c["saldo_inicial"] + c["total_ingresos"] - c["total_egresos"], c["saldo_final"])
        self.assertEqual(c["flujo_neto"], c["total_ingresos"] - c["total_egresos"])
        self.assertEqual(c["saldo_final"], tablero.obtener(self.actor_admin())["saldo_neto"])   # no hay movimientos posteriores: coincide con el fondo

    def test_COR03_el_detalle_suma_exactamente_los_totales(self):
        corte = cortes.consultar(self.actor_admin(), self.FEB, self.MAR)
        self.assertEqual(sum(i["monto_abonado"] for i in corte["ingresos"]), corte["resumen"]["total_ingresos"])
        self.assertEqual(sum(e["monto"] for e in corte["egresos"]), corte["resumen"]["total_egresos"])
        self.assertTrue({"numero_socio", "nombre_completo", "concepto", "metodo_pago", "referencia", "monto_abonado"} <= set(corte["ingresos"][0]))

    def test_COR04_limites_de_fecha_ultimo_y_primer_segundo(self):
        adm = self.actor_admin()
        ene = cortes.consultar(adm, date(2026, 1, 1), date(2026, 1, 31))["resumen"]
        self.assertEqual((ene["total_ingresos"], ene["total_egresos"], ene["saldo_final"]), (D("2250.00"), D("1200.00"), D("1050.00")))   # incluye 23:59:59 del 31 (el pago de las 00:00:00 del 1.º de febrero ya no)
        feb = cortes.consultar(adm, self.FEB, date(2026, 2, 1))["resumen"]
        self.assertEqual(feb["total_ingresos"], D("300.00"))                                # 00:00:00 del 1.º pertenece a febrero
        self.assertEqual(feb["saldo_inicial"], ene["saldo_final"])

    def test_COR05_cortes_contiguos_encadenan_saldos_y_la_suma_de_flujos_cuadra(self):
        adm = self.actor_admin()
        meses = [(date(2026, 1, 1), date(2026, 1, 31)), (date(2026, 2, 1), date(2026, 2, 28)), (date(2026, 3, 1), date(2026, 3, 31))]
        por_mes = [cortes.consultar(adm, a, b)["resumen"] for a, b in meses]
        self.assertEqual(por_mes[0]["saldo_inicial"], D("0.00"))
        for anterior, siguiente in zip(por_mes, por_mes[1:]):
            self.assertEqual(anterior["saldo_final"], siguiente["saldo_inicial"])
        total = cortes.consultar(adm, date(2026, 1, 1), date(2026, 3, 31))["resumen"]
        self.assertEqual(sum(c["flujo_neto"] for c in por_mes), total["flujo_neto"])
        self.assertEqual(total["saldo_final"], por_mes[-1]["saldo_final"])

    def test_COR06_un_movimiento_nuevo_cambia_el_corte_del_dia_exactamente(self):
        adm, hoy = self.actor_admin(), date.today()
        base = cortes.consultar(adm, hoy, hoy)["resumen"]
        self.assertEqual((base["total_ingresos"], base["total_egresos"]), (D("0.00"), D("0.00")))
        cargos.generar_extraordinario(adm, "Cooperación nueva", D("700.00"), id_usuario=2)
        pagos.registrar_pago(adm, 2, "EFECTIVO", None, {cargo_id("Cooperación nueva", "S-0001"): D("450.10")})
        egresos.registrar(adm, "Gasto de hoy", "Servicios", D("120.05"))
        c = cortes.consultar(adm, hoy, hoy)["resumen"]
        self.assertEqual((c["saldo_inicial"], c["total_ingresos"], c["total_egresos"], c["flujo_neto"], c["saldo_final"]),
                         (D("2469.50"), D("450.10"), D("120.05"), D("330.05"), D("2799.55")))
        self.assertEqual(c["saldo_final"], tablero.obtener(adm)["saldo_neto"])

    def test_COR07_rangos_invalidos_y_periodos_sin_movimientos(self):
        adm = self.actor_admin()
        with self.assertRaisesRegex(ReglaNegocioError, "anterior"):
            cortes.consultar(adm, self.MAR, self.FEB)
        with self.assertRaisesRegex(ReglaNegocioError, "posterior a hoy"):
            cortes.consultar(adm, self.FEB, date.today() + timedelta(days=1))
        vacio = cortes.consultar(adm, date(2025, 1, 1), date(2025, 1, 31))["resumen"]
        self.assertEqual((vacio["saldo_inicial"], vacio["total_ingresos"], vacio["saldo_final"]), (D("0.00"),) * 3)

    def test_COR08_exportacion_pdf_y_csv(self):
        c = self.admin()
        url = "/panel/cortes/?fecha_inicio=2026-02-01&fecha_fin=2026-03-31"
        pdf = c.get(url + "&formato=pdf")
        self.assertEqual((pdf["Content-Type"], pdf.content[:5]), ("application/pdf", b"%PDF-"))
        csv = c.get(url + "&formato=csv")
        texto = csv.content.decode("utf-8-sig")
        self.assertTrue(csv["Content-Type"].startswith("text/csv"))
        for esperado in ("Saldo inicial,1050.00", "Total ingresos,3150.00", "Total egresos,1730.50", "Flujo neto,1419.50", "Saldo final,2469.50"):
            self.assertIn(esperado, texto)
        self.assertEqual(self.socio(1).get(url + "&formato=pdf").status_code, 403)

    def test_COR09_la_pantalla_muestra_el_desglose_completo(self):
        t = self.html(self.admin().get("/panel/cortes/?fecha_inicio=2026-02-01&fecha_fin=2026-03-31"))
        for esperado in ("$1,050.00", "$3,150.00", "$1,730.50", "$1,419.50", "$2,469.50", "Exportar PDF", "Exportar CSV", "SPEI-884201", "FAC-2026-0310"):
            self.assertIn(esperado, t)

    def test_COR10_guardar_corte_es_una_instantanea_inmutable(self):
        adm = self.actor_admin()
        folio = cortes.guardar(adm, self.FEB, self.MAR, "  cierre   de prueba ")
        g = next(x for x in cortes.listar_guardados(adm) if x["id_corte"] == folio)
        self.assertEqual((g["saldo_inicial"], g["total_ingresos"], g["total_egresos"], g["saldo_final"], g["observaciones"]),
                         (D("1050.00"), D("3150.00"), D("1730.50"), D("2469.50"), "cierre de prueba"))
        self.assertTrue(self.viola_restriccion("UPDATE cortes_caja SET total_ingresos = 0"))
        with self.assertRaises(PermisoDenegadoError):
            cortes.guardar(self.actor_socio(1), self.FEB, self.MAR)
        r = self.admin().post("/panel/cortes/guardar/", {"fecha_inicio": "2026-02-01", "fecha_fin": "2026-03-31", "observaciones": "web"}, follow=True)
        self.assertIn("guardado", self.html(r))


class AltasTest(PruebaConBD):
    def test_ALT01_cuotas_mensuales_idempotentes_y_solo_miembros_activos(self):
        adm = self.actor_admin()
        self.assertEqual(cargos.generar_cuotas_mensuales(adm, 4, 2026), 4)                  # S-0005 está de baja
        self.assertEqual(cargos.generar_cuotas_mensuales(adm, 4, 2026), 0)                  # repetir el periodo no duplica
        self.assertEqual(self.uno("SELECT COUNT(*) FROM cargos WHERE periodo_mes = 4 AND periodo_anio = 2026"), 4)
        self.assertEqual(self.uno("SELECT COUNT(*) FROM cargos WHERE periodo_mes = 4 AND id_usuario = 6"), 0)
        self.assertEqual(self.uno("SELECT concepto FROM cargos WHERE periodo_mes = 4 AND id_usuario = 2"), "Cuota Ordinaria Abril 2026")

    def test_ALT02_cargo_extraordinario_a_todos_o_a_uno(self):
        adm = self.actor_admin()
        self.assertEqual(cargos.generar_extraordinario(adm, "Evento anual", D("100")), 4)
        self.assertEqual(cargos.generar_extraordinario(adm, "Multa", D("50"), id_usuario=3), 1)
        self.assertEqual(self.uno("SELECT COUNT(*) FROM cargos WHERE concepto = 'Multa' AND id_usuario = 3"), 1)
        with self.assertRaises(ReglaNegocioError):
            cargos.generar_extraordinario(adm, "Multa", D("50"), id_usuario=6)                # miembro de baja
        with self.assertRaises(NoEncontradoError):
            cargos.generar_extraordinario(adm, "Multa", D("50"), id_usuario=1)                # el admin no es miembro

    def test_ALT03_alta_edicion_y_baja_de_miembros(self):
        adm, c = self.actor_admin(), self.admin()
        r = c.post("/panel/miembros/nuevo/", {"numero_socio": "S-0099", "nombre_completo": "  Nuevo   Socio ", "correo": "NUEVO@asociacion.test",
                                              "cuota_mensual_base": "650", "password": "Clave#1234"})
        self.assertEqual(r.status_code, 302)
        nuevo = self.uno("SELECT id_usuario FROM usuarios WHERE numero_socio = 'S-0099'")
        self.assertEqual(self.uno("SELECT nombre_completo FROM usuarios WHERE id_usuario = %s", [nuevo]), "Nuevo Socio")
        self.assertIsNotNone(self.actor("nuevo@asociacion.test", "Clave#1234"))
        base = {"numero_socio": "S-0098", "nombre_completo": "Otro", "correo": "otro@asociacion.test", "cuota_mensual_base": "1", "password": "Clave#1234"}
        for cambio, texto in [({"numero_socio": "S-0001"}, "número de socio"), ({"correo": "admin@asociacion.test"}, "correo"),
                              ({"password": "corta"}, "al menos 8")]:
            self.assertIn(texto, self.html(c.post("/panel/miembros/nuevo/", {**base, **cambio})))
        miembros.editar(adm, nuevo, "S-0099", "Nuevo Socio", "nuevo@asociacion.test", D("650"), False)          # baja lógica
        self.assertIsNone(self.actor("nuevo@asociacion.test", "Clave#1234"))
        with self.assertRaisesRegex(ReglaNegocioError, "dado de baja"):
            pagos.registrar_pago(adm, nuevo, "EFECTIVO", None, {1: D("1")})
        self.assertEqual(self.uno("SELECT COUNT(*) FROM usuarios WHERE id_usuario = %s", [nuevo]), 1)            # no se borra nada

    def test_ALT04_cambiar_mi_contrasena(self):
        c = self.socio(1)
        r = c.post("/cuenta/password/", {"actual": "equivocada", "nueva": "Nueva#1234", "confirmar": "Nueva#1234"})
        self.assertIn("no es correcta", self.html(r))
        r = c.post("/cuenta/password/", {"actual": CLAVE_SOCIO, "nueva": "Nueva#1234", "confirmar": "Nueva#1234"})
        self.assertEqual(r.status_code, 302)
        self.assertIsNone(self.actor("socio1@asociacion.test", CLAVE_SOCIO))
        self.assertIsNotNone(self.actor("socio1@asociacion.test", "Nueva#1234"))


class ArquitecturaTest(unittest.TestCase):
    """Capas: presentacion -> negocio -> persistencia; dominio es compartido y no depende de nadie."""

    def _importa(self, capa):
        import ast
        from pathlib import Path
        for f in (Path(__file__).resolve().parent.parent / capa).rglob("*.py"):
            for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                if isinstance(n, ast.Import):
                    yield f.name, [a.name for a in n.names]
                elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                    yield f.name, [n.module] + [f"{n.module}.{a.name}" for a in n.names]

    def test_ARQ01_la_presentacion_no_toca_persistencia(self):
        for archivo, mods in self._importa("presentacion"):
            self.assertFalse(any(m.split(".")[0] == "persistencia" for m in mods), f"{archivo} importa persistencia")

    def test_ARQ02_el_negocio_no_usa_django(self):
        for archivo, mods in self._importa("negocio"):
            self.assertFalse(any(m.split(".")[0] == "django" for m in mods), f"{archivo} importa django")

    def test_ARQ03_el_dominio_es_puro(self):
        for archivo, mods in self._importa("dominio"):
            self.assertFalse(any(m.split(".")[0] in ("django", "negocio", "persistencia", "presentacion") for m in mods), archivo)

    def test_ARQ04_la_persistencia_no_conoce_negocio_ni_presentacion(self):
        for archivo, mods in self._importa("persistencia"):
            self.assertFalse(any(m.split(".")[0] in ("negocio", "presentacion") for m in mods), archivo)


if __name__ == "__main__":
    unittest.main()

-- Datos semilla de PRUEBA (reproducibles: fechas fijas de 2026)
-- Credenciales:  admin@asociacion.test / Admin#2026   ·   socio1..5@asociacion.test / Socio#2026  (socio5 está de baja)
-- Cuadre esperado: recaudado 5400.00 · gastado 2930.50 · saldo 2469.50
-- Corte 2026-02-01 a 2026-03-31: inicial 1050.00 · ingresos 3150.00 · egresos 1730.50 · final 2469.50
BEGIN;

INSERT INTO usuarios (id_usuario, numero_socio, nombre_completo, correo, password_hash, rol, cuota_mensual_base, activo, fecha_registro) VALUES
  (1, NULL, 'Administrador General', 'admin@asociacion.test', '$2b$10$9/nb5YSXumQAv1DOGrM5qecNY2/Ew5W7SJSM8yv3RvXtGTms4l3ue', 'ADMIN', 0, TRUE, '2026-01-01 08:00:00'),
  (2, 'S-0001', 'Ana Beltrán Ruiz', 'socio1@asociacion.test', '$2b$10$E7GzSZ.E2.jx2ASPv2SGSuIgBEBWdDUG2cZ.rtpbdAGo7bh0GcECq', 'MIEMBRO', 500, TRUE, '2026-01-01 08:00:00'),
  (3, 'S-0002', 'Bruno Cárdenas López', 'socio2@asociacion.test', '$2b$10$E7GzSZ.E2.jx2ASPv2SGSuIgBEBWdDUG2cZ.rtpbdAGo7bh0GcECq', 'MIEMBRO', 500, TRUE, '2026-01-01 08:00:00'),
  (4, 'S-0003', 'Carla Domínguez Paz', 'socio3@asociacion.test', '$2b$10$E7GzSZ.E2.jx2ASPv2SGSuIgBEBWdDUG2cZ.rtpbdAGo7bh0GcECq', 'MIEMBRO', 750, TRUE, '2026-01-01 08:00:00'),
  (5, 'S-0004', 'Diego Escobar Vela', 'socio4@asociacion.test', '$2b$10$E7GzSZ.E2.jx2ASPv2SGSuIgBEBWdDUG2cZ.rtpbdAGo7bh0GcECq', 'MIEMBRO', 500, TRUE, '2026-01-01 08:00:00'),
  (6, 'S-0005', 'Elena Fuentes Mora', 'socio5@asociacion.test', '$2b$10$E7GzSZ.E2.jx2ASPv2SGSuIgBEBWdDUG2cZ.rtpbdAGo7bh0GcECq', 'MIEMBRO', 300, FALSE, '2026-01-01 08:00:00');

INSERT INTO cargos (id_cargo, id_usuario, tipo_cargo, concepto, periodo_mes, periodo_anio, monto_total, monto_pagado, saldo_pendiente, estatus, fecha_emision, fecha_vencimiento) VALUES
  (1, 2, 'CUOTA_MENSUAL', 'Cuota Ordinaria Enero 2026', 1, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-01-01', '2026-01-10'),
  (2, 3, 'CUOTA_MENSUAL', 'Cuota Ordinaria Enero 2026', 1, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-01-01', '2026-01-10'),
  (3, 4, 'CUOTA_MENSUAL', 'Cuota Ordinaria Enero 2026', 1, 2026, 750.00, 750.00, 0.00, 'LIQUIDADO', '2026-01-01', '2026-01-10'),
  (4, 5, 'CUOTA_MENSUAL', 'Cuota Ordinaria Enero 2026', 1, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-01-01', '2026-01-10'),
  (5, 6, 'CUOTA_MENSUAL', 'Cuota Ordinaria Enero 2026', 1, 2026, 300.00, 300.00, 0.00, 'LIQUIDADO', '2026-01-01', '2026-01-10'),
  (6, 2, 'CUOTA_MENSUAL', 'Cuota Ordinaria Febrero 2026', 2, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-02-01', '2026-02-10'),
  (7, 3, 'CUOTA_MENSUAL', 'Cuota Ordinaria Febrero 2026', 2, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-02-01', '2026-02-10'),
  (8, 4, 'CUOTA_MENSUAL', 'Cuota Ordinaria Febrero 2026', 2, 2026, 750.00, 750.00, 0.00, 'LIQUIDADO', '2026-02-01', '2026-02-10'),
  (9, 5, 'CUOTA_MENSUAL', 'Cuota Ordinaria Febrero 2026', 2, 2026, 500.00, 0.00, 500.00, 'PENDIENTE', '2026-02-01', '2026-02-10'),
  (10, 2, 'EXTRAORDINARIO', 'Cooperación Evento Anual 2026', NULL, NULL, 200.00, 200.00, 0.00, 'LIQUIDADO', '2026-02-01', '2026-03-31'),
  (11, 3, 'EXTRAORDINARIO', 'Cooperación Evento Anual 2026', NULL, NULL, 200.00, 0.00, 200.00, 'PENDIENTE', '2026-02-01', '2026-03-31'),
  (12, 4, 'EXTRAORDINARIO', 'Cooperación Evento Anual 2026', NULL, NULL, 200.00, 0.00, 200.00, 'PENDIENTE', '2026-02-01', '2026-03-31'),
  (13, 5, 'EXTRAORDINARIO', 'Cooperación Evento Anual 2026', NULL, NULL, 200.00, 0.00, 200.00, 'PENDIENTE', '2026-02-01', '2026-03-31'),
  (14, 2, 'CUOTA_MENSUAL', 'Cuota Ordinaria Marzo 2026', 3, 2026, 500.00, 500.00, 0.00, 'LIQUIDADO', '2026-03-01', '2026-03-10'),
  (15, 3, 'CUOTA_MENSUAL', 'Cuota Ordinaria Marzo 2026', 3, 2026, 500.00, 250.00, 250.00, 'PARCIAL', '2026-03-01', '2026-03-10'),
  (16, 4, 'CUOTA_MENSUAL', 'Cuota Ordinaria Marzo 2026', 3, 2026, 750.00, 0.00, 750.00, 'PENDIENTE', '2026-03-01', '2026-03-10'),
  (17, 5, 'CUOTA_MENSUAL', 'Cuota Ordinaria Marzo 2026', 3, 2026, 500.00, 0.00, 500.00, 'PENDIENTE', '2026-03-01', '2026-03-10'),
  (18, 4, 'EXTRAORDINARIO', 'Multa por inasistencia', NULL, NULL, 150.00, 150.00, 0.00, 'LIQUIDADO', '2026-03-02', '2026-03-20');

INSERT INTO pagos (id_pago, id_usuario, registrado_por, fecha_pago, monto_total_recibido, metodo_pago, referencia) VALUES
  (1, 2, 1, '2026-01-05 10:30:00', 500.00, 'EFECTIVO', NULL),
  (2, 3, 1, '2026-01-12 12:00:00', 500.00, 'TARJETA', 'TPV-55012'),
  (3, 4, 1, '2026-01-08 09:20:00', 750.00, 'TRANSFERENCIA', 'SPEI-771203'),
  (4, 5, 1, '2026-01-31 23:59:59', 500.00, 'EFECTIVO', NULL),
  (5, 6, 1, '2026-02-01 00:00:00', 300.00, 'EFECTIVO', NULL),
  (6, 2, 1, '2026-02-06 09:15:00', 700.00, 'TRANSFERENCIA', 'SPEI-884201'),
  (7, 3, 1, '2026-02-20 16:45:00', 300.00, 'EFECTIVO', NULL),
  (8, 4, 1, '2026-02-09 11:05:00', 400.00, 'EFECTIVO', NULL),
  (9, 2, 1, '2026-03-04 11:00:00', 500.00, 'EFECTIVO', NULL),
  (10, 3, 1, '2026-03-10 10:10:00', 450.00, 'EFECTIVO', NULL),
  (11, 4, 1, '2026-03-15 13:40:00', 500.00, 'EFECTIVO', NULL);

INSERT INTO detalle_pagos (id_pago, id_cargo, monto_abonado) VALUES
  (1, 1, 500.00),
  (2, 2, 500.00),
  (3, 3, 750.00),
  (4, 4, 500.00),
  (5, 5, 300.00),
  (6, 6, 500.00),
  (6, 10, 200.00),
  (7, 7, 300.00),
  (8, 8, 400.00),
  (9, 14, 500.00),
  (10, 7, 200.00),
  (10, 15, 250.00),
  (11, 8, 350.00),
  (11, 18, 150.00);

INSERT INTO egresos (registrado_por, concepto, categoria, monto, fecha_egreso, comprobante_ref) VALUES
  (1, 'Renta de salón de asambleas', 'Servicios', 1200.00, '2026-01-15 09:00:00', 'FAC-2026-0101'),
  (1, 'Papelería y consumibles', 'Papelería', 180.50, '2026-02-10 14:30:00', 'NV-0455'),
  (1, 'Mantenimiento de instalaciones', 'Mantenimiento', 650.00, '2026-02-28 18:00:00', 'FAC-2026-0203'),
  (1, 'Evento anual: renta de equipo', 'Eventos', 900.00, '2026-03-12 11:20:00', 'FAC-2026-0310');

INSERT INTO cortes_caja (generado_por, fecha_inicio, fecha_fin, saldo_inicial, total_ingresos, total_egresos, flujo_neto, saldo_final, fecha_generacion, observaciones) VALUES
  (1, '2026-02-01', '2026-03-31', 1050.00, 3150.00, 1730.50, 1419.50, 2469.50, '2026-04-01 09:00:00', 'Corte de ejemplo febrero-marzo 2026');

-- Las filas con id explícito no avanzan la secuencia: se alinea para que los siguientes INSERT no choquen.
SELECT setval(pg_get_serial_sequence('usuarios', 'id_usuario'), (SELECT MAX(id_usuario) FROM usuarios));
SELECT setval(pg_get_serial_sequence('cargos', 'id_cargo'), (SELECT MAX(id_cargo) FROM cargos));
SELECT setval(pg_get_serial_sequence('pagos', 'id_pago'), (SELECT MAX(id_pago) FROM pagos));

COMMIT;

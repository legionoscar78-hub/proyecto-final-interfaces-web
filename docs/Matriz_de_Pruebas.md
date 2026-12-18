# Matriz de pruebas de seguridad y cuadre financiero (Entregable 3)

Evidencia ejecutable: `python -m unittest tests.test_matriz -v` → **46 pruebas, 0 fallas**.
Cada prueba corre sobre una base PostgreSQL temporal (`<DB_NAME>_pruebas`, con los datos semilla) y dentro de una transacción que se revierte, así que se pueden repetir sin ensuciar tu base real.

Datos semilla: ids `1` admin · `2` Ana (S-0001) · `3` Bruno (S-0002) · `4` Carla (S-0003) · `5` Diego (S-0004) · `6` Elena (S-0005, de baja).
Cuadre de referencia: recaudado **$5,400.00**, gastado **$2,930.50**, saldo neto **$2,469.50**.

## (a) Bloqueo de acceso cruzado entre miembros (RBAC / IDOR)

| ID | Prueba | Resultado esperado | Estado |
|---|---|---|---|
| SEG-01 | Anónimo abre cualquier URL de `/panel/`, `/portal/` o `/cuenta/` | 302 → `/ingresar/` | ✔ |
| SEG-02 | Miembro abre las 14 pantallas de administración (incluido el PDF del corte) | 403 en todas | ✔ |
| SEG-03 | Miembro envía POST para crear egreso, cuotas, cargo, pago, miembro, editar miembro o guardar corte | 403 y **ninguna** tabla cambia (conteos y hash de contraseña idénticos) | ✔ |
| SEG-04 | Ana pide el recibo de Bruno (`/portal/pagos/<id_bruno>/`) y viceversa; barrido de **todos** los folios | 404 en los ajenos y en los inexistentes (misma respuesta: no se revela que existen); 200 solo en los propios | ✔ |
| SEG-05 | El estado de cuenta y «Mis pagos» de Ana | No aparece ningún nombre, cargo ni recibo de otros; el saldo coincide con la suma de sus cargos | ✔ |
| SEG-06 | Cada servicio de negocio llamado con un actor MIEMBRO (listar pagos, egresos, tablero, corte, registrar pago/egreso…) | `PermisoDenegadoError`; `mi_recibo` de un folio ajeno → `NoEncontradoError` | ✔ |
| SEG-07 | El administrador abre `/portal/` | 403 (el portal es solo de miembros) | ✔ |
| SEG-08 | Contraseñas y login | Todas las contraseñas son bcrypt (`$2…`), ninguna en texto plano; clave mala, correo inexistente y miembro de baja reciben **el mismo** mensaje; la BD rechaza guardar texto plano | ✔ |
| SEG-09 | Se da de baja a un miembro con sesión abierta | Su siguiente petición lo envía al login y ya no puede entrar | ✔ |
| SEG-10 | POST sin token CSRF (egreso, logout) | 403; con token, el login funciona | ✔ |
| SEG-11 | `UPDATE`/`DELETE` directos sobre `pagos`, `detalle_pagos` y `cortes_caja` | La base los rechaza (triggers de inmutabilidad) | ✔ |
| SEG-12 | Insertar un pago o egreso «registrado por» un MIEMBRO; abonar a un cargo de otro miembro | La base lo rechaza (triggers de roles y de propietario) | ✔ |

## (b) Liquidación de cargos en múltiples parcialidades

Cargo de prueba: «Reparación del techo» de $1,000.00 a Diego.

| ID | Prueba | Resultado esperado | Estado |
|---|---|---|---|
| PAR-01 | Cargo recién emitido | `PENDIENTE`, pagado 0, saldo 1000 | ✔ |
| PAR-02 | Abonos de 300 (efectivo), 500 (transferencia) y 200 (tarjeta) | `PARCIAL 300/700` → `PARCIAL 800/200` → `LIQUIDADO 1000/0`; 3 filas de detalle que suman 1000 | ✔ |
| PAR-03 | Con 900 pagados, abono de 100.01 | Rechazado («excede su saldo pendiente»); el cargo y los pagos quedan igual | ✔ |
| PAR-04 | Cargo liquidado recibe un abono de 0.01 | Rechazado; ya no aparece entre los cargos abiertos | ✔ |
| PAR-05 | Un recibo reparte 250.50 + 249.50 entre dos cargos | Total del recibo 500 = suma de su detalle; 2 filas de detalle | ✔ |
| PAR-06 | Recibo con un abono válido y otro excesivo | **No se guarda nada** (atomicidad ACID): mismos conteos de pagos/detalle y mismo estado del cargo | ✔ |
| PAR-07 | Trazabilidad de un abono | Guarda fecha/hora exacta, monto, método, referencia y quién lo capturó | ✔ |
| PAR-08 | Abonos 100.10 + 200.20 + 300.30 y luego 399.40 | `PARCIAL 600.6/399.4` → `LIQUIDADO 1000/0` (sin errores de punto flotante) | ✔ |
| PAR-09 | Validaciones: transferencia sin folio, método inválido, sin abonos, 3 decimales, negativo, cargo de otro miembro | Todas rechazadas con mensaje claro | ✔ |
| PAR-10 | Pago desde la web con dos cargos | Redirige al recibo; ambos cargos quedan `PARCIAL` | ✔ |
| PAR-11 | POST con el cargo de otro miembro inyectado | Se ignora: el saldo ajeno no cambia | ✔ |
| PAR-12 | `UPDATE` directo que paga de más o deja un estatus incoherente | La base lo rechaza (restricciones `CHECK`) | ✔ |

## (c) Descuento de egresos sobre el fondo acumulado

| ID | Prueba | Resultado esperado | Estado |
|---|---|---|---|
| EGR-01 | Fondo inicial → registrar egreso de 500.25 | Gastado 2,930.50 → **3,430.75**; saldo 2,469.50 → **1,969.25**; recaudado sin cambio; `recaudado − gastado = saldo` | ✔ |
| EGR-02 | Registro desde la web | El tablero muestra $3,430.75 y $1,969.25; el folio aparece en «Egresos» | ✔ |
| EGR-03 | Concepto/categoría vacíos, monto 0, negativo, 3 decimales, fecha futura | Rechazados; el total gastado no cambia | ✔ |
| EGR-04 | Un miembro intenta registrar un egreso (servicio y web) | `PermisoDenegadoError` / 403 | ✔ |

## (d) Cuadre exacto del corte de caja por rango de fechas

| ID | Prueba | Resultado esperado | Estado |
|---|---|---|---|
| COR-01 | Corte 01/02/2026 – 31/03/2026 | Inicial **1,050.00** · ingresos **3,150.00** · egresos **1,730.50** · flujo **1,419.50** · final **2,469.50** | ✔ |
| COR-02 | Fórmulas y fondo | `inicial + ingresos − egresos = final`; el saldo final coincide con el fondo del tablero | ✔ |
| COR-03 | Detalle | La suma del detalle de ingresos (por miembro, concepto y método) y de egresos es **igual** a los totales | ✔ |
| COR-04 | Límites de fecha | El pago de las 23:59:59 del 31/01 cae en enero (ingresos 2,250.00; final 1,050.00) y el de las 00:00:00 del 01/02 en febrero (300.00); el saldo inicial de febrero = saldo final de enero | ✔ |
| COR-05 | Enero, febrero y marzo por separado | Saldos encadenados; la suma de flujos = flujo del trimestre | ✔ |
| COR-06 | Pago de 450.10 y egreso de 120.05 hechos hoy | El corte de hoy da 450.10 / 120.05 / 330.05 y saldo final 2,799.55 = fondo del tablero | ✔ |
| COR-07 | Fin anterior a inicio, fin futuro, periodo sin movimientos | Rechazados con mensaje / saldos en cero | ✔ |
| COR-08 | Exportación | PDF válido (`%PDF-`) y CSV con los cinco totales; un miembro recibe 403 | ✔ |
| COR-09 | Pantalla del corte | Muestra los cinco importes, botones de exportación y el detalle (p. ej. folio de transferencia y comprobantes) | ✔ |
| COR-10 | Guardar corte | Instantánea con los mismos totales; es inmutable; solo ADMIN; funciona desde la web | ✔ |

## Otras comprobaciones

| ID | Prueba | Estado |
|---|---|---|
| ALT-01 | Cuotas del mes: solo miembros activos; repetir el periodo no duplica (índice único) | ✔ |
| ALT-02 | Cargo extraordinario a todos o a uno; rechaza miembros de baja y administradores | ✔ |
| ALT-03 | Alta, edición y baja lógica de miembros (duplicados rechazados, nada se borra, no se les puede cobrar de baja) | ✔ |
| ALT-04 | Cambio de la contraseña propia | ✔ |
| ARQ-01…04 | Arquitectura en capas: la presentación no importa persistencia; el negocio no importa Django; el dominio es puro; la persistencia no conoce capas superiores | ✔ |

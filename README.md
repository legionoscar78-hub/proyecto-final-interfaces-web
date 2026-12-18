# Control Financiero y Cuotas de Asociación — versión simplificada

Aplicación web (Python + Django + PostgreSQL) que cubre **todos los puntos del planteamiento del proyecto integrador**, con la mínima
cantidad de piezas: un solo usuario de base de datos, un solo CSS y sin dependencias de más.

| Punto del planteamiento | Dónde está |
|---|---|
| 2. Roles y RBAC (ADMIN / MIEMBRO, sin IDOR) | `presentacion/permisos.py`, `negocio/autorizacion.py`, `negocio/portal.py` |
| 3.1 Miembros, cuota mensual, cargos extraordinarios (a uno o a todos) | `negocio/miembros.py`, `negocio/cargos.py` |
| 3.2 Pagos con parcialidades, estatus automático, abonos inmutables | `negocio/pagos.py` + triggers/CHECK del esquema |
| 3.3 Egresos y fondo acumulado (recaudado, gastado, saldo neto) | `negocio/egresos.py`, `negocio/tablero.py` |
| 3.4 Corte de caja por rango de fechas, pantalla + PDF + CSV | `negocio/cortes.py`, `presentacion/exportadores.py` |
| 4. Arquitectura en capas, ACID, bcrypt, sesiones, validación de rol y propiedad | ver abajo |
| 5. Esquema estándar (usuarios, cargos, pagos, detalle_pagos, egresos, cortes_caja) | `base_de_datos/esquema.sql` |
| 6.1 Script DDL con restricciones y semillas | `base_de_datos/esquema.sql` + `semillas.sql` |
| 6.2 Aplicación funcional | esta carpeta |
| 6.3 Matriz de pruebas de seguridad y cuadre | `docs/Matriz_de_Pruebas.md` + `tests/test_matriz.py` |

## Levantar la página

Necesitas **PostgreSQL** corriendo (cualquier versión 14 o superior) y un usuario con permiso para crear bases de datos (por ejemplo `postgres`).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env       # y escribe en .env tu DB_USER / DB_PASSWORD / DB_PORT de PostgreSQL
python iniciar_bd.py              # crea la base "control_asociacion", las tablas y los datos de prueba
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>. Cuentas de prueba (semillas):

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@asociacion.test` | `Admin#2026` |
| Miembros | `socio1@asociacion.test` … `socio4@asociacion.test` | `Socio#2026` |
| Miembro de baja (no puede entrar) | `socio5@asociacion.test` | `Socio#2026` |

`python iniciar_bd.py --reiniciar` borra las tablas y las deja como al principio; `--sin-datos` crea solo las tablas (para producción).
Si prefieres crear la base tú mismo: `psql -U postgres -c "CREATE DATABASE control_asociacion"` y luego ejecuta `base_de_datos/esquema.sql` y `semillas.sql`.
**Cambia o borra estas cuentas antes de entregar o desplegar.**

## Qué hace cada pantalla

**Administrador** (`/panel/`): tablero (total recaudado, total gastado, saldo neto), miembros (alta, edición, baja lógica, contraseña),
cargos (generar cuotas del mes — no duplica —, cargo extraordinario a un miembro o a todos), pagos (elige miembro → captura cuánto abona a
cada cargo abierto → recibo con folio), egresos y **corte de caja** (rango de fechas, desglose a/b/c/d, exportar PDF/CSV, guardar corte).

**Miembro** (`/portal/`): solo lectura de lo suyo — estado de cuenta (cargos, abonado, saldo pendiente), sus pagos y sus recibos.

## Arquitectura en capas

```
presentacion/  (vistas, formularios, plantillas, PDF/CSV)   ──►  negocio/  (reglas y autorización)  ──►  persistencia/  (SQL)
                                                  └──────────────────  dominio/  (excepciones, bcrypt, Actor)  ─────────────┘
```

- **presentacion** nunca importa `persistencia`; las vistas son delgadas (actor → servicio → plantilla).
- **negocio** no conoce Django: valida reglas, exige el rol en cada servicio y abre las transacciones.
- **persistencia** es el único lugar con SQL (siempre parametrizado).
- Lo verifica `tests/test_matriz.py` (clase `ArquitecturaTest`) analizando los `import`.

## Cómo se cumple lo técnico

- **ACID**: `registrar_pago` guarda el encabezado, cada abono y la actualización de los cargos dentro de **una** transacción
  (`persistencia.db.transaccion`); cada cargo que se abona se lee con `SELECT ... FOR UPDATE`, así dos cobros simultáneos al mismo cargo se
  turnan en vez de pisarse el saldo (el segundo ve el saldo ya descontado y, si excede, se rechaza). Si algo falla, no queda nada a medias. Los egresos y el
  guardado de cortes también van en transacción.
- **La base también se defiende** (`esquema.sql`): `CHECK` de montos positivos, `pagado ≤ total`, `saldo = total − pagado` y estatus
  coherente; índice único de una cuota por miembro y periodo; triggers que hacen **inmutables** los pagos, abonos y cortes guardados, exigen que
  solo un ADMIN registre pagos/egresos y que un abono se aplique solo a cargos del miembro que paga.
- **Seguridad**: contraseñas con bcrypt; sesión en cookie firmada y `HttpOnly`; la sesión se **revalida contra la BD en cada petición**
  (una baja o un cambio de rol la invalida); mensaje de login genérico y tiempo constante; CSRF; el portal obtiene el dueño de los datos
  **de la sesión, nunca de la URL**: un recibo ajeno responde 404 igual que uno inexistente.
- **Dinero**: `Decimal` en Python y `NUMERIC(12,2)` en PostgreSQL, sin números flotantes: los cuadres son exactos al centavo.
- **Fechas**: `DATE` para vencimientos y rangos y `TIMESTAMP` (hora local de la asociación) para pagos y egresos; el corte compara por día (inclusive) y el saldo inicial usa `fecha < inicio 00:00:00`.

## Pruebas

```powershell
python -m unittest tests.test_matriz -v      # 46 pruebas: seguridad, parcialidades, egresos, corte, altas y arquitectura
```

Crean una base temporal propia (`<DB_NAME>_pruebas`, con las semillas), la borran al terminar y revierten cada prueba; nunca tocan tu base real. Necesitan las mismas variables `DB_*` y permiso `CREATEDB`. La explicación de cada caso está en `docs/Matriz_de_Pruebas.md`.

## Estructura

```
base_de_datos/  esquema.sql · semillas.sql
config/         settings, urls, wsgi, entorno (lee .env)
dominio/        excepciones, seguridad (bcrypt), modelos (Actor, constantes)
persistencia/   db.py (SQL, transacciones, errores) · usuarios · cargos · pagos · egresos · reportes
negocio/        autenticacion · autorizacion · miembros · cargos · pagos · egresos · cortes · tablero · portal
presentacion/   permisos · formularios · vistas/ · exportadores · templates/ · static/css/estilos.css
tests/          base.py · test_matriz.py
docs/           Matriz_de_Pruebas.md
iniciar_bd.py   crea la base de datos PostgreSQL desde los .sql
.env.example    plantilla de conexión (copiar como .env)
```

## Alcance de esta versión simplificada

Frente al proyecto completo (`../ProyectoFinal`, con roles de base de datos separados, Row Level Security, límite de intentos de login,
cambio de contraseña con cierre de otras sesiones, etc.) aquí se dejó fuera: RLS y roles de BD (la app usa un solo usuario), paginación,
límite de intentos de login y despliegue con WSGI/HTTPS. Para producción cambia `DJANGO_DEBUG=False`, define `DJANGO_SECRET_KEY`, usa un
usuario de PostgreSQL sin permisos de superusuario y sirve detrás de HTTPS.

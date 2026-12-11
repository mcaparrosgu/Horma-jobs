---
type: plan
title: Cobro y condiciones de uso — Plan
description: Piezas, datos, ramas y costes de la spec 019 (paso 8b del PRD). Stripe Checkout alojado con pago único detrás de un solo módulo, una tabla de compras con dueña, el aviso firmado de Stripe, tres correos, «Tus compras» en Cuenta con el desistimiento, y las condiciones de uso. Sin agente; una migración; 0 € mientras esté apagado y 0 USD de evals. Dos ramas: condiciones y cobro.
tags: [plan, cobro, stripe, condiciones]
status: active
sources: [./spec.md, ./clarifications.md, ../015-privacidad-cuenta/plan.md, ../017-gasto-usuaria/plan.md, ../020-perfil-cuenta/plan.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Cobro y condiciones de uso — Plan

Rutas relativas a `horma/`, del 11-dic (`ed325d9`). Se construye sobre la 017 (`gasto-topes` y `gasto-pantallas`,
#138 y #139) y el bloque C de la 020 («Cuenta») fusionados. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** Checkout embebido o un formulario propio de pago (cargan el JavaScript de Stripe en
Horma; S3); suscripciones, clientes y productos guardados en Stripe (pago único y precio desde Admin; S5, S12); Stripe
Tax (S10); una numeración de facturas propia (S9); una tabla de avisos procesados (el estado de la compra basta; S8);
una pantalla de Admin para cada compra (el panel de Stripe; S29); un interruptor del cobro en Admin (S1); una casilla
para aceptar las condiciones (S24); y una pantalla de «lo que cambia» propia de las condiciones (la de la política;
S22). Lo nuevo: un módulo de Stripe, una tabla, un aviso web, tres pantallas, una página legal y tres correos.

## Arquitectura
```
botón de compra (017: hueco `compra`) ─> /comprar/{pase|paquete} ─ dos casillas ─> POST /api/compras
   ─> compras (pendiente; importe de Admin; casillas y condiciones con su versión)
   ─> cobro_stripe.crear_sesion(ref opaca, importe, IVA 21 % incluido, factura, 30 min) ─> 303 a Stripe Checkout
Stripe Checkout «Pagar 9,99 €» ─┬─> vuelta: /comprar/hecho?compra=ref ─> cobro_stripe.leer_sesion ─┐
                                └─> POST /api/cobro/aviso (firma) ──────────────────────────────────┴─> cobro.confirmar()
cobro.confirmar(): pendiente → pagada (una vez) + pases.activar(origen=compra) | paquetes(+5) + factura + correo
Cuenta › Tus compras ─> /cuenta/desistir/{ref} ─> POST /api/compras/{ref}/desistir
   ─> cobro.desistir(): devolución (RF-19.17) + fin del pase | paquete recortado + cobro_stripe.devolver + acuse
Stripe «charge.refunded» (hecha en su panel) ─> cobro.reflejar_devolucion()
worker.periodica (cada hora) ─> caducar pendientes · reintentar devoluciones · aviso de tres días
```

## Datos (migración `s19_cobro`; número, al fusionar)
- **`compras`** (con dueña, RLS, en el registro de tablas de la 015): `id`, `ref` (uuid, lo único que ve Stripe),
  `usuaria_id`, `producto` (`pase` o `paquete`; `CHECK`), `importe_cent`, `candidaturas` (20 o 5: las de la compra,
  para la cuenta de RF-19.17), `estado` (`pendiente`, `pagada`, `caducada`, `fallida`, `desistida`; `CHECK`),
  `casillas` jsonb (los dos textos y su versión), `condiciones_version`, `stripe_sesion`, `stripe_pago`,
  `factura_url`, `pase_id` (FK `pases`) o `paquete_id` (FK `paquetes`), `creada_en`, `pagada_en`, `desistida_en`,
  `devuelto_cent`, `devolucion` (`pendiente`, `hecha` o `fallida`; nula sin desistir), `devolucion_intentos`,
  `aviso_fin_en`. Índices por (`usuaria_id`, `pagada_en`) y únicos por `ref` y `stripe_sesion`.
- **`paquetes`** (017): `desistido_en` timestamptz; al desistir, `candidaturas` pasa a las usadas (S15). El saldo de la
  017 (suma de `paquetes` menos `de_paquete`) no cambia de fórmula.
- **`pases`** (017): `origen` ya admite `compra`. Al desistir, `hasta = now()`; el encadenado siguiente se mueve a
  `desde = now()` con sus días (S17).
- **`ajustes_sistema`**: `precio_pase_cent` (999) y `precio_paquete_cent` (399), con su fábrica.
- **`usuarias`**: `condiciones_version` y `condiciones_vistas_en` (como `politica_version`, 0055) y `avisos_fin_pase`
  boolean, `true` de fábrica (RF-19.12).
- **Funciones** (`SECURITY DEFINER`, como `canjear_codigo` de la 017): `confirmar_compra(ref, sesion, pago, importe)`
  (pendiente → pagada y activa, o nada si ya lo estaba) y `ventas_mes()` (agregados de RF-19.25, sin identificadores).
- **Sin migrar datos:** no hay compras antes de esta spec.

## Rama `condiciones` (L; RF-19.20 a 19.24) · primero, ~1 día
- **Textos (`web/legal.py`):** `CONDICIONES` con `version`, `fecha`, `cambios` y la versión con la parte del pago;
  `vigente(cobro_encendido)` elige cuál. `datos()` la devuelve con la de la política.
- **Página (`web/static/condiciones.html`):** como `aviso-legal.html` (cabecera común, `legal.js` para la responsable
  y la versión); la parte del pago en un bloque que `legal.js` enseña o cambia por «Hoy Horma no cobra…» según
  `/api/legal` (RF-19.21). Ruta sin sesión en `web/routers/paginas.py`, junto a `/privacidad`.
- **Versión vista:** `routers/auth.py` y `services/cuenta.py` comparan también `condiciones_version`;
  `politica-nueva.html` y `.js` enseñan lo que cambia de las dos y registran las dos al seguir.
- **Entrada y enlaces:** la línea de RF-19.23 en `static/index.html`; enlace a las condiciones en la portada, en
  «Cuenta» (enlaces legales) y en el aviso legal; punto de contacto en `aviso-legal.html` (RF-19.24).
- **Política y proveedores:** Stripe en `proveedores.html` y en la política, versión nueva (RF-19.24); Stripe en
  `docs/revision-lineas-rojas.md` (RF-15.28).

## Rama `cobro` (P, C, F, D, A; RF-19.1 a 19.19, 19.25 a 19.29) · después, ~3 días
- **Ajustes (`config.py`, `.env.example`):** `horma_cobro_modo` (`apagado`), `stripe_clave_secreta`,
  `stripe_secreto_aviso`, `stripe_iva` (id del tipo de IVA). `Ajustes.cobro_para(es_admin)` dice si el cobro está
  encendido para ella; la comprobación de arranque de RF-19.1, en `web/arranque.py` (prefijos `sk_test_` y `sk_live_`).
- **Stripe (`web/cobro_stripe.py`, único que importa `stripe`):** `crear_sesion(ref, producto, importe_cent, vuelta)`
  (`mode = payment`, `price_data` en EUR con `tax_rates = [stripe_iva]`, `submit_type = pay`, `locale = es`,
  `invoice_creation.enabled`, `client_reference_id = ref`, `expires_at` a 30 min, sin `customer` ni
  `setup_future_usage`), `leer_sesion(id)`, `devolver(pago, importe_cent, clave_idempotencia)`, `factura_url(sesion)`
  y `leer_aviso(cuerpo, firma)` (`construct_event`). Un `StripeSimulado` con la misma interfaz para los tests.
- **Servicio (`web/services/cobro.py`):** `productos(s, usuaria)` (para `compra` en `/api/uso`, con los textos y
  precios), `crear_compra`, `confirmar` (llama a `confirmar_compra` y, en la misma transacción, a `pases.activar` o
  inserta el paquete; luego factura y correo), `devolucion(s, compra)` (la cuenta de RF-19.17, con el orden de
  paquetes de S15), `desistir`, `reflejar_devolucion` y `periodica` (caducar, reintentar devoluciones con su alerta a
  las 24 h y el aviso de tres días).
- **Rutas (`web/routers/cobro.py`):** `POST /api/compras` (`exigir_csrf`, límite de ritmo de RF-4.6d; 404 si el cobro
  no está encendido para ella), `GET /api/compras` («Tus compras»), `GET /api/compras/{ref}` (estado; consulta a
  Stripe si está pendiente), `GET` y `POST /api/compras/{ref}/desistir` (lo que se devuelve; confirmar con
  `exigir_csrf`), `POST /api/cobro/aviso` (sin sesión ni CSRF; firma obligatoria; eventos `checkout.session.completed`,
  `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`,
  `invoice.finalized`, `charge.refunded` y `charge.dispute.created`; 200 a los demás) y `GET /api/avisos/fin-pase/baja`
  (enlace firmado). Páginas `/comprar/{producto}`, `/comprar/hecho` y `/cuenta/desistir/{ref}` en `paginas.py`.
- **Uso (`web/services/uso.py`, 017):** `compra` deja de ser siempre nulo: `cobro.productos()` cuando el cobro está
  encendido para ella.
- **Pantallas (`static/`):** `comprar.html` y `comprar.js` (RF-19.5, 19.8), `desistir.html` y `desistir.js` (RF-19.15),
  «Tus compras» en `configuracion.js` (la «Cuenta» de la 020; RF-19.14) y la confirmación de borrar la cuenta
  (RF-19.26). `candidaturas.js` y `ofertas.js` ya pintan el hueco `compra` (017): solo se comprueba que lleven a
  `/comprar/…`. Textos en `textos.js`.
- **Correos (`web/correo_cobro.py`):** confirmación, acuse y aviso de tres días, con `correo_usuaria.enviar` y una
  regla propia en el guardia (S20): con el cobro en `real`, la dirección de la cuenta; si no, solo la lista de pruebas.
  El modelo de formulario de desistimiento, en el cuerpo. Una marca en `compras` por cada correo, para no repetir.
- **Admin (`static/costes.html` y `costes.js`, `web/services/costes.py`, `web/routers/costes.py`):** «Precios» (`GET`
  y `PUT /api/costes/precios`, `POST /api/costes/precios/fabrica`, con `exigir_admin_con_csrf`) y «Ventas del mes»
  (`ventas_mes()`).
- **Guion (`scripts/stripe_preparar.py`):** crea una vez el tipo de IVA del 21 % incluido y el aviso web hacia
  `https://<dominio>/api/cobro/aviso` con sus siete eventos, y da sus ids y el secreto para `.env`. Idempotente; en
  modo de prueba, 0 €. Mar no toca el panel salvo para activar los métodos de pago.
- **Caddy (spec 018):** `/api/cobro/aviso` responde por el dominio público (no está bajo `/admin`).
- **Documentación, al cerrar:** `specs/system.md` (tabla `compras`, el módulo de Stripe y RT-20 matizado), README, PRD
  paso 8b y `specs/index.md`.

## Costes
| Qué | Cuánto |
|---|---|
| Construir y probar (modo de prueba de Stripe, tests sin red, sin agente) | 0 € y 0 USD |
| Al mes, apagado | 0 € |
| Por cobro, encendido | 1,5 % + 0,25 €: 0,40 € en un pase y 0,31 € en un paquete (F8, 7); Bizum, lo mismo; la factura de Stripe, 0,4 % con tope de 2 USD (0,04 € en un pase; S9) |
| Por desistimiento | Lo devuelto; Stripe no devuelve su comisión (0,40 € en un pase) |
| Por disputa | 20 € (F8, 7) |
| Fijo para encender (no es de esta spec) | Alta de autónoma y gestoría, ~110-160 € al mes el primer año (F8, 6) |
| **Sobre del paso** | **0 USD** de modelo y **0 €**: no hay gasto que medir |

## Riesgos
- **Cobrar de verdad sin querer:** tres modos con `apagado` de fábrica, el arranque que se niega con claves mezcladas
  (RF-19.1) y `real` solo con el OK escrito de Mar.
- **Activar sin cobrar o cobrar sin activar:** aviso firmado, importe comparado, consulta a la vuelta y estado
  idempotente (RF-19.7, 19.8); la puerta lo prueba con el panel de Stripe.
- **Textos legales sin revisar por una persona:** se construyen con F25 y van al abogado antes de encender (⚖️ en las
  aclaraciones); el Real Decreto-ley 44/2026 está sin convalidar: si cambia, se cambia el texto, no el flujo.
- **Bizum en Stripe:** lo aprueba Stripe y pide un número de registro mercantil que una autónoma puede no tener; si
  no lo aprueba, solo tarjeta (S6). No cambia el código.
- **Cruces:** `static/configuracion.js` (020, bloque C), `uso.py`, `candidaturas.js` y `ofertas.js` (017),
  `routers/auth.py`, `legal.py` y `politica-nueva.js` (015). La 019 empieza con la 017 y el bloque C de la 020 en
  `main`; la segunda rama trae `main` antes de fusionar.

## Ramas y orden
1. `condiciones` (L), del 7 al 8-ene: hace falta para el paso 9 aunque el cobro siga apagado.
2. `cobro` (P, C, F, D, A), del 8 al 14-ene, con `condiciones` fusionada (usa su versión).

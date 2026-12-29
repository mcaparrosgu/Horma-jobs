---
type: tasks
title: Cobro y condiciones de uso — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 019 (paso 8b del PRD), en dos ramas — las condiciones de uso, primero, y el cobro con Stripe en modo de prueba y apagado —, cada tarea con su test, sin agente, con una migración, 0 € y 0 USD, y un solo lote de pruebas de Mar en el servidor (D-262, D-297, D-330, D-341).
tags: [tareas, cobro, stripe, condiciones]
status: active
sources: [./plan.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Cobro y condiciones de uso — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Cuándo (D-330):** del 7 al 14-ene, en el carril A, con la 017 (#1 y #2) y el bloque C de la 020 («Cuenta») en
  `main`. Unos 4 días: `condiciones`, ~1; `cobro`, ~3.
- **Ramas:** dos, un PR cada una, construidas enteras sin parar salvo en las 🛑: `condiciones` (L) y `cobro` (P, C, F,
  D y A), por este orden.
- **Cruces:** `static/configuracion.js` (020), `services/uso.py`, `candidaturas.js` y `ofertas.js` (017),
  `routers/auth.py`, `legal.py` y `politica-nueva.js` (015). Antes de cada rama, `main` al día.
- **Gasto:** 0 USD de modelo (sin agente) y 0 € (Stripe en modo de prueba). Ninguna clave real de Stripe en este paso.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`, sin red: Stripe simulado y avisos firmados con un secreto de prueba.
  Toda tarea de pantalla se da por hecha con las capturas de `node tests/capturas.js` a 1280 y 390 px, en claro y en
  oscuro, mirando alineación y simetría (`AGENTS.md`).
- **Pruebas manuales (D-262):** un solo lote, en T20.

### Spec
- [x] T00 — 🛑 Aclaraciones, spec, plan y tareas, firmadas por Mar el 11-dic (~19:00), por su resumen de una página:
  «Firmo» (D-262, D-342). Con D-341 (las dos casillas, obligatorias para pagar).
- [ ] T01 — 🛑 Mar: abrir la cuenta de Stripe en modo de prueba (DEP-10; ~10 min, 0 €) antes del 7-ene y dejar las
  claves de prueba en `.env` (local) y `.env.produccion` (servidor). El carril A corre `scripts/stripe_preparar.py`
  (T08) con ellas.

### L · `condiciones` (RF-19.20 a 19.24) · 7 y 8-ene
- [x] T02 — Condiciones de uso en `/condiciones` (RF-19.20, 19.21): el texto con el índice de RF-19.20, el aviso de
  D-284 literal y la línea de F25; la parte del pago, con los dos ejemplos de RF-19.17, solo con el cobro encendido.
  - **Test:** sin sesión responde 200; con el cobro `apagado`, «Hoy Horma no cobra: el pase llega con un código.» y sin
    precios; con `real`, la parte del pago y otra versión; con `prueba`, la parte del pago solo para administradoras;
    el aviso de D-284 y «No uses Horma ni otras herramientas para quitar esa marca.», literales; datos de la
    responsable desde los ajustes; enlaces desde la portada, «Cuenta» y el aviso legal.
- [x] T03 — Versión de las condiciones vista al entrar y línea de la entrada (RF-19.22, RF-19.23).
  - **Test:** quien entra por primera vez queda con la versión vigente; con una versión nueva, al entrar ve lo que
    cambia antes de seguir y, al seguir, se registran la política y las condiciones; la línea de la entrada, con los
    dos enlaces.
- [ ] T04 — Punto de contacto en el aviso legal; Stripe en la política (versión nueva), en proveedores y en
  `docs/revision-lineas-rojas.md` (RF-19.24).
  - **Test:** el aviso legal lleva el correo de contacto con «también para pedirnos que retiremos una oferta»; la
    política sube de versión y nombra a Stripe con su finalidad, lo que recibe, su país y el plazo de lo que guarda.
- [x] T05 — Cierre del bloque: capturas de las condiciones (con y sin la parte del pago), la entrada y «lo que cambia»;
  suite en verde y PR.

### C · `cobro` (RF-19.1 a 19.19, 19.26 a 19.29) · del 8 al 14-ene
- [x] T06 — Modos del cobro y arranque (RF-19.1): `HORMA_COBRO_MODO`, claves en `config.py` y `.env.example`.
  - **Test:** `apagado` de fábrica: `compra` nulo y rutas de compra 404; `prueba`: solo administradoras; `real` no
    arranca con `sk_test_`, sin secreto del aviso o sin datos de la responsable; `prueba` no arranca con `sk_live_`; el
    registro dice qué falta.

- [x] T07 — Migración `0070_s19_cobro`: `compras`, `paquetes.desistido_en`, precios en
  `ajustes_sistema`, `avisos_fin_pase` en `usuarias` y `confirmar_compra`; `compras` en el registro de tablas con
  dueña, con RLS (RF-19.26).
  - **Test:** el de RT-22 (la base frente al registro) en verde; una usuaria no lee las compras de otra; `CHECK` de
    producto y estado.
  - La migración que se fusione después de la 0070 conserva los `cobro_*` del CHECK de `alertas` (la 0075 también lo toca).
- [x] T08 — `web/cobro_stripe.py`, su simulado y `scripts/stripe_preparar.py` (RF-19.27; S30, S31).
  - **Test:** `import-linter` impide importar `stripe` fuera del módulo; la sesión lleva `mode = payment`, EUR,
    `submit_type = pay`, `locale = es`, el tipo de IVA, `invoice_creation`, `client_reference_id` y caducidad, y no
    lleva `customer`, correo ni `setup_future_usage`; `leer_aviso` rechaza una firma mala; el guion es idempotente
    (simulado).
- [x] T09 — Precios en Admin y botones de compra (RF-19.2, RF-19.4).
  - **Test:** cambiar y volver al de fábrica; un precio nuevo vale para la compra siguiente y no cambia las hechas;
    `GET /api/uso` devuelve en `compra` los productos de cada caso de RF-19.4 con su precio, y nulo con el cobro
    apagado; los botones llevan a `/comprar/…`.
- [x] T10 — Pantalla antes de pagar y crear la compra (RF-19.3, 19.5, 19.6, 19.9; D-341).
  - **Test:** los textos de RF-19.5 con los valores de Admin y de la 017, y el de «Empieza el…» con un pase en vigor;
    «Ir al pago» desactivado hasta marcar las dos; la API rechaza la compra sin las dos; el importe sale del servidor
    aunque la página mande otro; se guardan los textos y versiones de las casillas y de las condiciones; CSRF y límite
    de ritmo; capturas.
- [x] T11 — Confirmar el pago por el aviso firmado y a la vuelta (RF-19.7, 19.8).
  - **Test:** el aviso activa el pase (encadenado si hay otro) o suma el paquete una sola vez, también repetido o fuera
    de orden; la vuelta antes del aviso activa y el aviso después no repite; firma mala, 400; importe o moneda
    distintos, nada y alerta; cancelada, fallida o caducada, «No se ha cobrado nada.»; la pendiente caduca a los 30
    minutos; capturas de la vuelta.
  - Nota: el aviso no pasa por `exigir_cobro`; `/comprar/hecho` va antes de `/comprar/{producto}`; confirmar con `confirmar_compra` en sesión de sistema. Capturas de la vuelta hechas el 29-dic.
- [x] T12 — Correo de confirmación y factura (RF-19.10, 19.11, 19.13).
  - **Test:** sale una vez por compra, corto y sin datos de la responsable, con el PDF adjunto con todo lo de RF-19.10
    (también el modelo de formulario y el enlace a la factura; D-450); sin PDF no sale, se reintenta y crea la
    alerta; con el cobro en `prueba` solo va a la lista de pruebas y en `real`, a la dirección de la cuenta aunque
    `HORMA_ENVIO_MODO` siga en `prueba`; `invoice.finalized` guarda el enlace si llega después.
  - El enlace «Ver la factura» de «Tus compras», en T13. Sin enlace de factura, el correo espera 10 minutos.
- [x] T13 — «Tus compras» y desistir (RF-19.14 a 19.17, 19.19).
  - **Test:** «Tus compras» tras «Esta sesión», solo con compras; «Desistir del contrato aquí» los días 1 a 14 y no el
    15; la cuenta de RF-19.17 con 0, 1, 3, 19 y 20 usadas y con dos paquetes (del más antiguo al más nuevo); con 0 €,
    la frase de S16 en lugar del botón; confirmar acaba el pase y adelanta el encadenado, o recorta el paquete; pide la
    devolución con clave de idempotencia; el acuse sale con fecha y hora; los códigos de pase no tienen desistimiento;
    capturas.
  - Nota: en los tests del cobro, no uses `ana@ejemplo.test` (choca con los de «Avísame»). Al volver de Stripe, una
    compra `desistida` va a `/cuenta`. Ver si tras comprar se retoman las candidaturas en espera o guardadas, como al canjear.
- [x] T14 — Devoluciones y disputas desde Stripe; la periódica (RF-19.16, 19.18).
  - **Test:** una devolución que falla se reintenta y a las 24 h crea la alerta; `charge.refunded` hecho en el panel
    acaba el pase o quita el paquete sin otro correo; `charge.dispute.created` crea una alerta sin identificadores.
  - Nota: los textos de `cobro_devolucion` y `cobro_disputa` están en `alertas._formato`; supuestos en S40.
- [ ] T15 — Aviso de tres días antes de acabar el pase y su baja (RF-19.12).
  - **Test:** con el reloj falso, sale una vez por pase comprado; no sale con otro encadenado, con pase de código ni
    tras «No quiero estos avisos»; la baja funciona sin sesión con el enlace firmado y falla con uno manipulado.
  - Relevo (29-dic, nada hecho): `compras.aviso_fin_en` y `usuarias.avisos_fin_pase` ya existen (0070). Ficha firmada como en `services/avisame.py` (Fernet; la baja no caduca) o la del correo de ofertas (#73). Ruta `GET /api/avisos/fin-pase/baja`, sin sesión ni CSRF; periódica: `_cobro` en `worker.py`. Se manda con `correo_usuaria.enviar_del_cobro` (sin PDF), con el texto de RF-19.12 y sin datos de la responsable (D-450); el pase comprado es el que tiene `compras.pase_id` y `hasta` a 3 días o menos, sin otro pase que empiece justo detrás.

- [x] T16 — Borrar la cuenta y descargar los datos con compras (RF-19.26).
  - **Test:** la confirmación de borrar dice lo que se pierde con pase o saldo de paquete; borrar quita las compras;
    «Descargar mis datos» las incluye sin identificadores de Stripe que no sean los suyos.

- [ ] T18 — Cierre del bloque: capturas de RF-19.28; suite en verde; `specs/system.md` (tabla `compras`, el módulo de
  Stripe y RT-20 matizado), README, PRD (paso 8b) y `specs/index.md`; PR.
  - Antes de encender (T21): los precios van escritos en `services/avisame.py` e `index.html`; una sola fuente, la de Admin. Si es menos de un día y sin migración, en T18.
  - Relevo (29-dic): capturas de RF-19.28 hechas hasta T13 (`Extra Horma jobs\cobro-capturas`); faltan las del aviso de tres días, si lleva pantalla de baja. `main` traído (0070 tras la 0071); revisar la CI del #71 tras ese merge. En la base local del carril, la 0070 se bajó y se subió con la cadena nueva.
- [ ] T19 — Recorrido en local con Stripe en modo de prueba, con Playwright (0 €): compra de un pase y de un paquete
  con la tarjeta de prueba; el botón final de Stripe dice «Pagar 12,99 €» (captura); la vuelta activa; desistir y ver la
  devolución en el modo de prueba de Stripe. Lo que falle se anota aquí como tarea.

### Puerta del paso 8b
- [ ] T20 — 🛑 Lote de pruebas de Mar (D-262), en el servidor, con el cobro en `prueba`, los pasos de la spec
  («Puerta del paso 8b», 2 y 3) y la lectura de las condiciones (~15 min). Antes, el carril A corre
  `scripts/stripe_preparar.py` en el servidor (aviso web en el dominio).

### Encender (no cierra el paso)
- [ ] T21 — 🛑 Encender el cobro (`HORMA_COBRO_MODO=real`), solo con el OK escrito de Mar y con: el «sí» del abogado
  (DEP-04, dosier de F25 con los ⚖️ de las aclaraciones), los trámites previos, la cuenta de Stripe verificada con el
  NIF en las facturas, Bizum pedido en el panel, la factura confirmada (S9) y las claves reales en el servidor.
  ⚠️ Un cobro real no se deshace solo: se devuelve.

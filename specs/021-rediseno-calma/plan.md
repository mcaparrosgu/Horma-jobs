---
type: plan
title: Rediseño «Calma» y «Avísame» — Plan
description: Piezas, archivos, ramas, orden, cruces, coste y riesgos de la spec 021 (paso 13 del PRD). Solo frontend, salvo «Avísame» (migración 0072, dos correos y un contador) y la demo pública, que se genera con un comando. 0 USD de modelo.
tags: [plan, frontend, rediseno, correo, privacidad]
status: active
sources: [./spec.md, ./clarifications.md, ../006-rediseno-2c/spec.md, ../020-perfil-cuenta/plan.md]
generated: { at: 2026-12-23 }
verified: { by: human, at: 2026-12-23 }
stale_after: null
---

# Rediseño «Calma» y «Avísame» — Plan

## Simple primero
Mismo HTML, CSS y JavaScript sin marco ni compilación. Las pantallas piden los mismos datos a las mismas rutas: cambia
cómo se pintan. Los iconos son SVG propios; la CSP no se toca.

**Descartado:** un marco de interfaz o una librería de componentes (otra pieza que mantener para diez pantallas); un
selector de acento en la web (S2); un servicio de listas de correo para «Avísame» (otra cuenta y otro proveedor con datos
personales, cuando ya hay SES); guardar los correos sin confirmar (S11).

## Piezas

| Pieza | Archivos | Tarea |
|---|---|---|
| Tokens, radios, letra, botones y aviso de error | `tokens.css`, `estilo.css`, `sw.js` (versión), `theme-color` en cada HTML, `manifest.webmanifest`; guía en `006/spec.md` | T01 |
| Muestra del acento | `tests/capturas.js` (variable `ACENTO`) | T01 |
| Menú flotante | `comun.js`, `tema.js`, `estilo.css`, `routers/paginas.py`, `routers/tareas.py`, `entrevista.html` (nueva: hoy vive dentro de `perfil.html`) | T02 |
| Perfil en pestañas | `perfil.html`, `perfil.js`, `routers/paginas.py` | T03 |
| Cuenta y «Envío automático» | `configuracion.html`, `configuracion.js`, `envio-automatico.html` y su `.js` (nuevos), `envio.js`, `pendientes.js` (enlace) | T04 |
| Ofertas: fila, chips, panel y tarjeta | `ofertas.html`, `ofertas.js`, `rango.js`, `estilo.css` | T05 |
| Ofertas: detalle y «Añadir oferta» | `ofertas.html`, `ofertas.js`, `textos.js` | T06 |
| Entrevista | `entrevista.html`, `entrevista.js`, `dictado.js` | T07 |
| Candidaturas | `candidaturas.html`, `candidaturas.js`, `pendientes.js`, `uso.js` | T08 |
| Portada | `index.html`, `estilo.css`, imágenes en `static/portada/` | T09 |
| «Avísame», servidor | migración `0072`, `repositories/avisame.py`, `services/avisame.py`, `routers/avisame.py`, `canales/guardia.py`, `correo_usuaria.py`, `routers/correo.py` (rebotes), `queue/worker.py` (plazo), `config.py`, `.env.example` | T10 |
| «Avísame», pantallas | `index.html`, `avisame.js`, `aviso.html` y su `.js` (confirmar y borrarse), `costes.html`, `costes.js`, `privacidad.html`, `proveedores.html` | T11 |
| Demo pública | `tests/demo.js` (genera y comprueba), `tests/demo_datos.py` (lo inventado), `tests/demo_respuestas.js` (contesta con lo grabado); `demo-publica/` en `.gitignore` | T15 y T16 |
| Aviso único al abrir la venta | `services/avisame.py`, `routers/avisame.py`, `costes.html` | T12 |

## Datos de «Avísame» (migración 0072)
- `avisos_venta`: `id`, `correo_cifrado`, `correo_huella` (única: un correo, un aviso), `plan`, `version_consentimiento`,
  `confirmado_en`, `enviando_en`.
- `avisos_venta_dias`: `dia`, `plan`, `clics`, `correos`, `confirmados`; clave (`dia`, `plan`). Sin datos personales.
- Las dos, con RLS y sin permisos para la sesión de un usuario: solo se llega con la sesión del sistema. Fuera del
  registro de tablas con dueño (S18).
- **Enlaces:** `/aviso#…`, con un texto cifrado que lleva para qué es, el correo, el plan y la versión. La clave sale de
  `HORMA_CLAVE_DATOS`, separada por uso. Va tras `#`, que el navegador no manda al servidor: no queda en los registros.
  La página lo envía por `POST` al pulsar el botón.
- **Huella:** HMAC del correo en minúsculas, con clave. Un hash sin clave se podría adivinar.
- **Número:** la 0068 entra hoy con `ingesta-datos`; la 0069 es de `condiciones`; 0070 y 0071 están reservadas. Al
  fusionar, apunta a la última que haya en `main`.

## Ramas y orden
Una rama y un PR por fila, desde `main` al día; cada una deja la web entera. Días de F31, sin medir.

| Rama | Tareas | Fechas | Carril |
|---|---|---|---|
| `rediseno-base` | T01 | 24-dic | A |
| `rediseno-menu` | T02 | 25-dic | A |
| `rediseno-perfil` | T03 | 26-dic | A |
| `rediseno-cuenta` | T04 | 27 y 28-dic | A |
| `rediseno-ofertas` | T05 y T06 | 28 y 29-dic | A |
| `rediseno-entrevista` | T07 | 30 y 31-dic | A |
| `rediseno-candidaturas` | T08 | 31-dic y 1-ene | A |
| `rediseno-portada` | T09 | 1 y 2-ene | A |
| `demo` | T15 | 28 y 29-dic | B |
| `avisame-servidor` | T10 | 30-dic a 2-ene | **B** (recomendado) |
| `avisame` | T11 | 2 y 3-ene | A |
| `rediseno-repaso` | T13 | 3-ene | A |
| `demo-final` | T16 | 3-ene; sale el 4-ene | B |
| `avisame-venta` | T12 | Antes de abrir la venta | B |

**Por qué T10 en el B:** ese carril configura SES el 26 y 27-dic y hace el correo de ofertas nuevas (015, bloque N) el 7 y
8-ene, con las mismas piezas: baja por enlace cifrado, excepción de RT-20 y rebotes. Se escriben una vez, en T10, y el A
gana holgura al final. Ojo: en esos días el B tiene también lo técnico del paso 9; si no caben los dos, cede T10.

**La demo no copia código:** los ficheros de `static/` van tal cual. `demo_respuestas.js` se carga antes que los demás y
cambia `fetch`: un `GET` devuelve su fichero; lo demás, «En la demo no se guarda nada». Por eso toda pantalla nueva pide
sus datos por `/api` (RF-21.63).

**Si algo se retrasa:** cede primero «Avísame» (T10 y T11), después la portada (T09); pasan al 4-ene y ahí cede el
cobro.

## Cruces
- **`condiciones` (#40), antes que el rediseño.** Toca `index.html` (T09 y T11), `comun.js` (T02), `configuracion.html`
  (T04) y `legal.js`, que esta spec no toca. También `tests/capturas.js` (T01) y `specs/index.md`.
- **`ingesta-datos` (#39), hoy.** Toca `comun.js`, `estilo.css`, `ofertas.js` y `tests/capturas.js`, y añade «Jornada»: T05
  parte de ahí.
- **015, bloque N (carril B, 7 y 8-ene).** Añade su apartado a Cuenta, ya con el diseño de T04.
- **Demo.** T15 se construye con pantallas a medio rediseñar; T16 la regenera al acabar. Publicarla en el portfolio pide el
  permiso de Mar para ese repositorio.
- **Política de privacidad.** Sube de versión al encender «Avísame» (RF-21.59), con lo pendiente del envío (D-311). Stripe
  (019, T04) y el correo de ofertas (RF-15.35) añaden lo suyo después (S21).

## Coste
- Modelo: 0 USD. Ningún prompt ni agente cambia.
- Servicios: ninguno nuevo. SES cobra 0,10 USD por cada 1.000 correos
  ([precios](https://aws.amazon.com/ses/pricing/), 23-dic): con el tope de 100 al día, 0,30 USD al mes como mucho.
- Demo: 0 USD de modelo. El alojamiento, el del portfolio; si pidiera pagar algo, se pregunta antes.

## Riesgos

| Riesgo | Qué se hace |
|---|---|
| Unos 90 archivos de tests leen el HTML, el CSS o el JavaScript | Cada tarea cambia los suyos en el mismo commit; la suite entera, en la CI. Un test que protege un comportamiento se adapta, no se borra |
| T01 cambia toda la web de golpe | Solo tokens y componentes; capturas de todas las pantallas antes de abrir el PR |
| T02 es la tarea más apretada: el menú y sacar la entrevista de Perfil | Si no cabe en el día, el menú va con Entrevista apuntando a `/perfil/entrevista`, y la página propia pasa a T07 |
| La app instalada enseña archivos antiguos | Subir `VERSION` en `sw.js` en cada tarea que cambia `tokens.css` o `estilo.css` |
| Se usa «Avísame» para mandar correos a otros | Tres topes, una dirección solo recibe uno al día y el texto es fijo |
| Muchos rebotes dañan la reputación del dominio, que también manda los avisos del envío | El tope diario, la lista de supresión de AWS y el borrado al rebotar |
| La demo enseña algo real | Base propia y vacía; la comprobación de RF-21.68 borra lo generado si encuentra algo, también los datos de la responsable |
| AWS ve un uso distinto del solicitado | Contarlo en el caso de soporte el 26-dic (aclaraciones) |

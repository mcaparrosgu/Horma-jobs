---
type: plan
title: aplicacion-autonoma — Plan
description: Piezas y archivos de la spec 011. Parte 1 (cerrada) — medición de destinos y mejoras pequeñas, sin modelo ni migraciones. Parte 2 (firmada el 1-dic; D-178) — envío en modo prueba con el estado en una sola tabla (D-004), un agente nuevo y uno desaparcado, portal de mentira, canal de navegador en su contenedor, buzón con Amazon SES en Irlanda (D-180) y tareas programadas preparadas para Vercel.
tags: [plan, envio, medicion, correo, frontend, vercel]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-12-01 }
stale_after: null
---

# aplicacion-autonoma — Plan

# Parte 1 · Medición y mejoras pequeñas

Sin agentes, sin llamadas al modelo y sin tablas nuevas. Dos ramas, una por bloque: `envio-a` y `mejoras-m`.
Las rutas de archivo son las del 23-nov: se comprueban antes de tocar.

## Bloque A · Medición (RF-11.1)
- `assets/portales.json`: patrones de dirección por portal (Teamtailor, Personio, Greenhouse, Lever, Ashby,
  Workable, SmartRecruiters, Recruitee, Workday, SuccessFactors). Los vetados salen de
  `portales_vetados.json`, que ya existe.
- `tools/resolver_destino.py`: sigue las redirecciones con `tools/descargar.py` (solo `GET`, con su límite) y
  casa la dirección final. Código determinista con tests.
- `services/envios.py` (`medir_destinos`), `horma envios medir` (consola, por la API) y
  `GET /api/admin/envios/medicion` (solo admins): tabla portal · ofertas · exige cuenta.
- Simple primero: la medición se calcula al pedirla; no se guarda en ninguna tabla.

## Bloque M · Mejoras pequeñas (RF-11.25 a 11.30)
- **Aviso de dato personal:** `services/perfil.py` (`AVISO_DATO_PERSONAL`) ya lo genera; falta llevarlo hasta
  la respuesta de la API y pintarlo con `avisar()` en `perfil.js`. Primero, un test que reproduzca que no llega.
- **Fuente con 403:** en `flows/calificar_fuente.py` y `tools/descargar.py`, un 403 pasa a ser un resultado
  «no apta» con motivo, no una excepción.
- **Botones de archivo:** `estilo.css` (`input[type="file"]::file-selector-button`) y los botones de
  `ofertas.html` y `perfil.html`: la clase primaria y la secundaria de la guía.
- **Resaltado en «Añadir oferta»:** el borde del bloque seleccionado, en `ofertas.js` y `estilo.css`.
- **Barras sin borde:** quitar el `outline` de `.barra-compat` y de `.barra-avance .pista`; comprobar el
  contraste de la pista sin él, en claro y en oscuro.
- **Barra de rango:** componente nuevo en la guía (dos `input[type=range]` sobre una pista, con sus dos
  números); sustituye a las dos casillas en `ofertas.html` y `ofertas.js`. Sin librerías.

## Costes
0 USD: nada llama al modelo.

# Parte 2 · Envío y correo, en modo prueba (firmada el 1-dic)

Rutas relativas a `horma/`. Antes llegan los pasos 3, 11, 4 y 6, que tocan los mismos archivos: se comprueban antes de
tocar. Cada tabla nueva con dueña lleva su `usuaria_id`: «borrar mi cuenta» y «descargar mis datos» de la spec 015
recorren todas las tablas con dueña (F17).

## Arquitectura
- **Agentes:** uno nuevo, `rellenador-formulario` (modelo pequeño); uno desaparcado, `clasificador-respuesta`, con la
  etiqueta «confirmación». RT-01, RT-02 y RT-13 no cambian: el correo lo mueve el worker (o su ruta, en Vercel) y el
  navegador pide su trabajo a la API (D-256).
- **Estado en un solo sitio (D-004, confirmado):** la fila de `envios`. Cada paso (`preparar`, `responder`, `puerta`,
  `enviar`, `confirmar`) es una función que toma la fila con bloqueo (`FOR UPDATE SKIP LOCKED`), avanza un paso y la
  guarda; lanzarla dos veces no repite nada. La pausa es el estado `pendiente_de_ti`, no un punto de control. La única
  llamada a un agente vive en `flows/aplicar.py`, detrás de `Flow` (RT-12).
  - Descartado: un grafo de LangGraph con checkpointer, como `candidatura`. Guardaría el estado en dos sitios
    (checkpointer y `envios`), contra D-004, y es una pieza más que llevar a Vercel.
- **Dos interfaces con E/S,** en `web/`: `Canal` (leer formulario, enviar, confirmar) y `Buzon` (recoger, copiar).
- **Simple primero, descartado:** una IA que mira y pulsa (1-2 USD por formulario y obedece al texto de la página); un
  lector genérico de formularios con IA (frágil y caro); conectar el buzón de la usuaria (auditoría de Gmail); una
  pantalla de reglas aparte de «Qué buscas» (duplica la búsqueda).

```
candidatura ─▶ preparar ─▶ responder ─▶ puerta ─┬─▶ en_tanda ─▶ enviar ─▶ confirmar ─▶ enviada | sin_confirmar
 (existe)      Canal:      código +      código  └─▶ pendiente_de_ti ─(resuelto)─▶ responder
               formulario  agente
```

| Requisito | Dónde |
|---|---|
| RF-11.2 a 11.4b | `tools/regla_envio.py`; `web/services/envios.py`; `web/routers/envios.py`; `static/ofertas.*`, `textos.js` |
| RF-11.5 a 11.5c | Sección «Horma envía por ti» en la pantalla de Configuración de la spec 015; su router |
| RF-11.6 a 11.10b | `schemas/envio.py`; `agents/rellenador_formulario/`; `tools/responder_formulario.py`, `tools/clasificar_casilla.py`; `web/cifrado.py`; `static/candidaturas.*`; `evals/formulario/` |
| RF-11.11 a 11.16b | `flows/aplicar.py`; `tools/puerta_envio.py`; `web/services/envios.py`; `web/canales/guardia.py`; `web/portal_prueba/` |
| RF-11.17 y 11.17b | `web/canales/base.py`, `navegador.py` (cliente); contenedor `navegador-envio` con `pasos/mentira.py` |
| RF-11.18 a 11.20c | `web/buzon/base.py`, `local.py`, `ses.py`; `web/routers/correo.py`; `tools/emparejar_correo.py`; `flows/clasificar_respuesta.py` y `agents/clasificador_respuesta/` (existen) |
| RF-11.21 a 11.23b | Tareas `aviso_vispera`, `tanda`, `vigilar_portales`, `aviso_24h`, `limpiar_envios`; `web/routers/tareas.py`; `static/candidaturas.*`; `static/envios.*` (Admin, ya existe) |
| RF-11.35 a 11.35d | Las mismas piezas; ver «Vercel» |

## Datos (una migración por bloque, con el número que toque)
Con RLS por usuaria, salvo `portales_envio`.

| Tabla | Campos principales |
|---|---|
| `envio_usuaria` | usuaria (una fila), activo, pausado, copia de filtros, compatibilidad mínima, tope diario, hora, días, huso, reutilizar (`misma`, `parecida`, `nunca`), permiso de trabajo por país, guardar datos, dirección de Horma |
| `puestos_envio` | usuaria, puesto, nivel, activo |
| `portales_envio` | portal, admitido, en pausa, última comprobación, fallos seguidos, último fallo |
| `datos_envio` | usuaria, tipo (`nacionalidad`, `fecha_nacimiento`, `tipo_permiso`), valor cifrado, envío (si es de un solo uso) |
| `envios` | candidatura, usuaria, modo (`prueba`, `real`), origen (`por_mi`, `regla`, `igual`), canal, portal, estado, motivo, formulario y respuestas con origen (JSON), PDF del CV y de la carta, captura, enlace a la política, coste, intentos, fecha de tanda, horas |
| `correos_entrantes` | usuaria, envío, remitente, asunto, cuerpo (30 días), etiqueta, recibido el, deshecho el |
| De otras specs | `consentimientos` (015): tipos nuevos `envio` y `guardar_datos_envio`. Tabla de respuestas (016): origen nuevo `formulario` |

- Estados de `envios`: `preparando → pendiente_de_ti ⇄ en_tanda → enviando → enviada | sin_confirmar | fallida`, y
  `cancelada` o `enviala_tu` desde cualquiera antes de `enviando`. Desde `enviando` no se vuelve atrás.
- En `schemas/candidatura.py`: `OrigenEvento` suma `envio` y `correo`; `EtiquetaRespuesta` suma `confirmacion`.
- Una regla por usuaria: hay un solo «Qué buscas» (descartada una tabla de reglas aparte).

## Bloque B · Reglas de sistema, regla y Configuración, sin enviar nada (rama `envio-b`)
- `tools/regla_envio.py`: `entra(oferta, nota, regla, puestos, historial) -> (bool, motivo)`, código puro: el «y» de
  RF-11.3b y el desvío de RF-11.3c. Set de pares de ofertas etiquetados (método de F4): ningún rol ajeno entra.
- `web/services/envios.py`: activar (consentimiento, regla, dirección y puestos), pausar, parar todo,
  `que_entraria_hoy` y copia de filtros. Los routers solo llaman a servicios (RF-10.11).
- Puestos de envío: se siembran con los de nivel 1 (RF-12.10), activos; el resto, inactivos hasta que ella los marque.
- Pantalla: «Envíala por mí» e interruptor en `ofertas.*`; ventana de confirmación con el componente «Ventana» de la
  guía; sección en Configuración (RF-6.9). En este bloque, «Envíala por mí» deja el envío en `preparando`.

## Bloque C · Formulario y respuestas (rama `envio-c`)
- `schemas/envio.py`: `Campo` (id, etiqueta, tipo, obligatorio, opciones), `Formulario`, `Respuesta` (campo, valor,
  origen o `sin_respuesta`) e `instrucciones_embebidas`.
- `tools/responder_formulario.py`: campos fijos desde «Tu nombre y contacto» (013) y la dirección de Horma; reglas de
  RF-11.8; «misma pregunta» por texto normalizado; lo que queda, al agente.
- `tools/clasificar_casilla.py`: acuse, consentimiento o declaración personal, por listas de expresiones en español e
  inglés. Ante la duda, consentimiento (pausa).
- `agents/rellenador_formulario/`: entrada = preguntas pendientes, perfil con origen (sin contacto, por la puerta de la
  015) y respuestas guardadas si «parecida» está marcada. Test de que nunca recibe `datos_envio` (RT-09).
- `web/cifrado.py`: Fernet con `HORMA_CLAVE_DATOS` (`.env`, documentada en `.env.example`).
- `evals/formulario/` (~30 casos, español e inglés, con adversarias) y su umbral en `umbrales.json`.

## Bloque D · Estado, puerta, registro y portal de mentira (rama `envio-d`)
- `envios` y su máquina de estados; `flows/aplicar.py`; `tools/puerta_envio.py` (las ocho condiciones, con la lista de
  motivos). Sin el paso 3 construido, el punto 3 queda «sin comprobar».
- `ENCADENADOS["candidatura"]` crea el envío si la candidatura nació de «Envíala por mí» o de la regla.
- `web/portal_prueba/`: formularios HTML servidos por la API en `/_portal-prueba/…`, solo en modo prueba, con las
  variantes de RF-11.16.
- `web/canales/guardia.py` (RT-20): en modo prueba, un destino que no sea el portal de mentira lanza `EnvioBloqueado`,
  y un correo a una dirección fuera de `HORMA_CORREOS_PRUEBA`, también.
- Registro: `GET /api/envios/{id}`, con PDF y captura guardados en Postgres (`bytea`).

## Bloque F · Canal de navegador (rama `envio-f`)
- Contenedor `navegador-envio` (Playwright y Chromium, +300-500 MB) que pide a la API, con su clave (alcance `envio`),
  los pasos de navegador pendientes (`leer_formulario`, `enviar`, `confirmar`) y devuelve el resultado y la captura,
  como el ingestor reclama sus pasadas (D-256). El `Canal` de navegador, en la API, deja el paso pedido en la fila de
  `envios` y lo recoge al volver: el estado sigue en un solo sitio (D-004). Sin contraseña de la base ni clave del
  modelo. Si la imagen `ingestor-navegador` de la 014 (T37) sirve, se reutiliza.
- `pasos/mentira.py`: selectores y orden fijos. Captcha detectado por selector → `enviala_tu`, sin tocarlo. Captura de
  la página de «gracias».

## Bloque G · Dirección de Horma y respuestas (rama `envio-g`)
- 🛑 Antes (DEP-06, D-180): Mar compra el dominio y abre la cuenta de AWS. Se configura SES en `eu-west-1`: dominio
  verificado (DKIM), MX hacia SES, regla de recepción que guarda en S3 (cifrado, borrado a 30 días) y avisa por SNS.
  Claves de un usuario de AWS con permisos mínimos, en `.env` y documentadas en `.env.example`.
- `web/buzon/base.py`: `recoger()` y `copiar(correo, destino)`. `local.py` lee `.eml` de una carpeta. `ses.py` lee de
  S3 y copia con SES: `From` del dominio (DMARC no deja conservar el original) y `Reply-To` con el remitente original.
- Entrada: `POST /api/correo/entrante` recibe el aviso de SNS (firma comprobada) en Vercel; en local, la tarea
  `leer_buzon` lee S3 cada pocos minutos con el PC encendido. Las dos llaman a `procesar_correo()`.
- `tools/emparejar_correo.py` → `flows/clasificar_respuesta.py` → evento con origen `correo` y «Deshacer».
- Límite de copias por dirección y hora en `web/limites.py`, con alerta.
- Los correos de Horma a la usuaria (víspera, aviso de 24 h) salen por SES desde el dominio; las alertas a la
  administradora siguen por su SMTP. SES empieza en su modo de pruebas (solo direcciones verificadas): basta para esta
  parte; salir de él es de la parte 3.

## Bloque H · Tanda, control y vigilancia (rama `envio-h`)
- Tareas `aviso_vispera`, `tanda`, `vigilar_portales`, `aviso_24h` y `limpiar_envios` en el programador de la 014
  (RF-14.8). La hora, con el huso de la usuaria. Una tanda por usuaria y día (clave única por fecha).
- `tanda`: avanza los `en_tanda` hasta el tope; «Parar todo» y el apagado general (en `ajustes_sistema`, como los topes
  de la ingesta, D-169) se miran antes de cada envío.
- `static/candidaturas.*`: bloque «Horma envía por ti». `static/envios.*` (Admin): portales, «Reactivar» y apagado.

## Vercel (bloque V; `system.md`, Despliegue)
- Cada tarea programada es una función idempotente de la lista única de periódicas de la 018 (RF-18.2): la recorren
  el worker en local y `GET /api/sistema/periodicas` en Vercel, que llama Vercel Cron con
  `Authorization: Bearer <CRON_SECRET>`, con cerrojo (RF-18.3). Un solo camino: sin script de Windows para la tanda
  (D-261).
- Nada en disco: PDF, capturas y correos, en Postgres.
- Correo por aviso web (SNS → `POST /api/correo/entrante`), no por un proceso que escucha.
- El navegador, en su contenedor, pide el trabajo a la API: en local, junto al worker; con Horma en Vercel, en el
  servidor de ingesta de D-232 (D-256).
- La tanda a su hora y las tareas cada pocos minutos piden Vercel Pro, 20 USD al mes, contratado en el paso 11
  (semana 2, D-261); el plan gratuito admite una tarea al día, con hasta una hora de margen, y no admite uso
  comercial [L].

## Costes
| Concepto | Coste |
|---|---|
| Responder un formulario (modelo pequeño) | ~0,002 USD [E] |
| Clasificar un correo (modelo pequeño) | ~0,002 USD [E] |
| Navegador con pasos fijos | 0 USD de modelo |
| Por envío, con su candidatura | ~0,13-0,19 USD (F3) |
| Eval `formulario` (real, ~30 casos) | 🛑 ~0,1-0,3 USD por pasada [E]; estimación antes |
| Eval `respuestas` (real, 30 casos y los nuevos) | 🛑 ~0,1-0,2 USD por pasada [E]; estimación antes |
| Dominio | ~10-15 € al año |
| SES y S3 | Céntimos: 0,10 USD por 1.000 correos recibidos [L] |

Tres envíos al día caben en 1 USD, pero compiten con puntuar ofertas (RES-06; los topes, en el paso 8).

## Sin verificar
- Que SES reciba correo hoy en `eu-west-1`: lo hacía al lanzarse; la tabla de regiones vigente no se leyó. Si no, otra
  región de la UE.
- Entregabilidad de las copias de SES en Gmail y Outlook: se prueba en el bloque G.
- Si la imagen `ingestor-navegador` de la 014 sirve para el envío.
- El coste real de los evals, hasta medirlo.

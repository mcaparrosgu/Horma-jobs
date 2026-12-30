---
type: plan
title: aplicacion-autonoma — Plan
description: Piezas y archivos de la spec 011. Parte 1 (cerrada) — medición de destinos y mejoras pequeñas, sin modelo ni migraciones. Parte 2 (firmada el 1-dic; D-178) — envío en modo prueba con el estado en una sola tabla (D-004), un agente nuevo y uno desaparcado, portal de mentira, canal de navegador en su contenedor, buzón con Amazon SES en Irlanda (D-180), alertas de empleo leídas por código (bloque I; D-214, D-215 y D-307) y tareas programadas preparadas para producción.
tags: [plan, envio, medicion, correo, frontend, despliegue]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-12-09 }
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
- **Agentes:** uno nuevo, `rellenador-formulario` (modelo pequeño); uno desaparcado con el paso 10 (D-355),
  `clasificador-respuesta`, con la etiqueta «confirmación». RT-01, RT-02 y RT-13 no cambian: el correo lo mueve el worker (o la ruta del aviso web) y el
  navegador pide su trabajo a la API (D-256).
- **Estado en un solo sitio (D-004, confirmado):** la fila de `envios`. Cada paso (`preparar`, `responder`, `puerta`,
  `enviar`, `confirmar`) es una función que toma la fila con bloqueo (`FOR UPDATE SKIP LOCKED`), avanza un paso y la
  guarda; lanzarla dos veces no repite nada. La pausa es el estado `pendiente_de_ti`, no un punto de control. La única
  llamada a un agente vive en `flows/aplicar.py`, detrás de `Flow` (RT-12).
  - Descartado: un grafo de LangGraph con checkpointer, como `candidatura`. Guardaría el estado en dos sitios
    (checkpointer y `envios`), contra D-004, y es una pieza más que desplegar.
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
| RF-11.35 a 11.35d | Las mismas piezas; ver «Producción» |
| RF-11.36 a 11.36j | `tools/alertas/` (lectores y `reconocer`); `web/services/alertas.py`; `procesar_correo()` (bloque G); `tools/buscar_ofertas.py`; `static/ofertas.*`, `static/configuracion.*`, `static/img/alertas/`, `textos.js`; `scripts/medir_alertas.py` |

## Datos (una migración por bloque, con el número que toque)
Con RLS por usuaria, salvo `portales_envio`.

| Tabla | Campos principales |
|---|---|
| `envio_usuaria` | usuaria (una fila), activo, pausado, copia de filtros, compatibilidad mínima, tope diario, hora, días, huso, reutilizar (`misma`, `parecida`, `nunca`), permiso de trabajo por país, guardar datos |
| `direcciones_horma` | usuaria (una fila), dirección, creada el. Aparte de `envio_usuaria` porque se crea sin activar el envío (RF-11.36i) y la crea el bloque G, del carril B, sin esperar a la migración del bloque B, del A |
| `puestos_envio` | usuaria, puesto, nivel, activo |
| `portales_envio` | portal, admitido, en pausa, última comprobación, fallos seguidos, último fallo |
| `datos_envio` | usuaria, tipo (`nacionalidad`, `fecha_nacimiento`, `tipo_permiso`), valor cifrado, envío (si es de un solo uso) |
| `envios` | candidatura, usuaria, modo (`prueba`, `real`), origen (`por_mi`, `regla`, `igual`), canal, portal, estado, motivo, formulario y respuestas con origen (JSON), PDF del CV y de la carta, captura, enlace a la política, coste, intentos, fecha de tanda, horas |
| `correos_entrantes` | usuaria, envío, remitente, asunto, cuerpo (30 días), etiqueta, recibido el, deshecho el |
| `ofertas` (existe; bloque I) | Columna nueva `alerta_portal` (`indeed`, `infojobs`, `linkedin`; vacía en las demás). Una oferta de alerta lleva `usuaria_id`, `sin_texto_completo` y `id_externo`. Índice único por usuaria, portal e id externo |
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
- Migración: `correos_entrantes` y `direcciones_horma` (la dirección vive aparte para que el bloque I la cree sin activar
  el envío, RF-11.36i).
- `web/buzon/base.py`: `recoger()` y `copiar(correo, destino)`. `local.py` lee `.eml` de una carpeta. `ses.py` lee de
  S3 y copia con SES: `From` del dominio (DMARC no deja conservar el original) y `Reply-To` con el remitente original.
- Entrada: `POST /api/correo/entrante` recibe el aviso de SNS (firma comprobada) en producción; en local, la tarea
  `leer_buzon` lee S3 cada pocos minutos con el PC encendido. Las dos llaman a `procesar_correo()`.
- `tools/emparejar_correo.py` → evento con origen `correo`, sin modelo. Después de las cinco personas (D-355, bloque
  G2): `flows/clasificar_respuesta.py` → etiqueta, cambio de estado y «Deshacer»; y la tarea `aviso_24h`.
- Política de privacidad, versión única del paso 7 (D-311; T40): el envío, la dirección de Horma y su copia, los signos
  del dictado (D-321; su texto, en el bloque I) y, si aún no ha salido, el archivo original del CV (015, bloque O).
- Límite de copias por dirección y hora en `web/limites.py`, con alerta.
- Los correos de Horma a la usuaria (víspera y, con el paso 10, aviso de 24 h) salen por SES desde el dominio; las alertas a la
  administradora siguen por su SMTP. SES empieza en su modo de pruebas (solo direcciones verificadas): basta para esta
  parte; salir de él es de la parte 3.

## Bloque H · Tanda, control y vigilancia (rama `envio-h`)
- Tareas `aviso_vispera`, `tanda`, `vigilar_portales` y `limpiar_envios` (esta, en G) en el programador de la 014
  (RF-14.8); `aviso_24h`, con G2. La hora, con el huso de la usuaria. Una tanda por usuaria y día (clave única por fecha).
- `tanda`: avanza los `en_tanda` hasta el tope; «Parar todo» y el apagado general (en `ajustes_sistema`, como los topes
  de la ingesta, D-169) se miran antes de cada envío.
- `static/candidaturas.*`: bloque «Horma envía por ti». `static/envios.*` (Admin): portales, «Reactivar» y apagado.

## Bloque I · Alertas de empleo (rama `envio-i`; RF-11.36 a 11.36j; D-214, D-215, D-307 a D-309)
Después de la prueba con las cinco personas (D-355); los lectores (T48 y T49) ya están en `main`. Sin agente nuevo ni llamada nueva al modelo: el correo y sus ofertas los lee
el código, y la oferta no pasa por `analizador-oferta` al llegar (D-307).

```
correo ─▶ procesar_correo (G) ─┬─▶ copia a su correo (RF-11.18b), salvo una alerta con ofertas (D-308)
                               └─▶ reconocer: ¿From de la lista y DMARC «pass»? ── no ──▶ emparejar_correo (RF-11.19)
                                        │ sí
                                        ▼
        lector del portal (código) ─▶ [OfertaAlerta] ─▶ guardar: privada, «sin texto completo», sin repetir
        ─▶ cruzar con el catálogo (D-307) ─┬─ casa ─▶ ve la del catálogo, con su texto y su análisis
                                           └─ no ───▶ ve la suya; al preparar, pide el texto (RF-11.36f)
        ─▶ Ofertas, con «De tu alerta de <portal>» ─▶ se puntúa como las del catálogo (RF-11.36e)
```

- **Lectores** (`tools/alertas/`, código puro, sin red ni base): `base.py` con `OfertaAlerta` (portal, id externo,
  título, empresa, lugar, salario, extracto y enlace) y `leer(mensaje) -> list[OfertaAlerta]`; `indeed.py`,
  `infojobs.py` y `linkedin.py`. Parten de los prototipos de la prueba D-194 (`Horma-archivo\prueba-d194-4dic\`,
  fuera del repo). Biblioteca estándar (`email`, `html.parser`), sin dependencia nueva. Del correo solo salen esos
  campos: ni sus enlaces, ni el saludo, ni nombres de personas; el extracto, como mucho 500 caracteres y sin correos
  ni teléfonos. Enlace construido desde el id: Indeed, `https://es.indeed.com/viewjob?jk=<id>`; LinkedIn,
  `https://www.linkedin.com/jobs/view/<id>/`; InfoJobs y las de Indeed sin id, sin enlace (RF-11.36c).
- **Reconocer** (`tools/alertas/reconocer.py`): el dominio del `From` está en la lista (`indeed.com`, `infojobs.net` y
  `linkedin.com`, con sus subdominios) y el veredicto DMARC de SES es «pass», es decir, DKIM o SPF alineados con ese
  dominio (RF-11.36). Los tres portales publican DMARC y pasan en un correo de cada uno de la prueba; InfoJobs firma
  también con `sendgrid.info`, por eso no basta un DKIM cualquiera. El reenvío desde Gmail conserva la firma DKIM.
  Un portal sin lector activo (LinkedIn hasta pasar RF-11.36g) no se reconoce: su correo sigue RF-11.19.
- **Copia** (D-308): `procesar_correo` decide la copia después de leer. Una alerta reconocida de la que sale alguna
  oferta no se copia; todo lo demás sí: lo no reconocido, la alerta sin ofertas (RF-11.36h) y el código con el que
  Gmail confirma el reenvío.
- **Medida** (`scripts/medir_alertas.py <carpeta>`, RF-11.36g): lee `.eml` reales de fuera del repo y escribe solo
  recuentos por portal (ofertas anunciadas, leídas y con cada campo). El lector se activa con el 80 % o más. Los
  correos no se copian al repo; los tests usan correos inventados (`tests/fixtures/alertas/`).
- **Guardar** (`web/services/alertas.py`, `guardar(usuaria, ofertas)`): por código, una fila de `ofertas` por oferta,
  con `usuaria_id` (RLS de las propias), `alerta_portal`, `sin_texto_completo`, `id_externo` y estado `procesada`,
  con la `Oferta` compuesta por código (título, empresa, lugar con su código del INE, salario y modalidad por
  código; sector, familia y nivel sin dato) y el origen de cada campo en la línea del texto compuesto. Repetida
  (mismo portal e id o, sin id, mismo título, empresa y lugar normalizados) no se duplica: se renueva su fecha.
  NO llama a `recibir` con fuente (no son del catálogo) ni encadena RF-10.6h (su puesto no entra en «Qué buscas»).
- **Cruzar con el catálogo** (D-307; `alertas.cruzar`, SQL, 0 USD): si la oferta de la alerta ya está en el catálogo
  común (abierta, procesada y no repetida), su fila queda con `repetida_de` apuntando a la del catálogo. Casan por
  el id y el dominio del enlace en Indeed y LinkedIn (el `id` de sus conectores de Apify es el `jk` y el número de
  `jobs/view`; se ve en sus muestras) y, en InfoJobs y las demás, por la huella blanda de D-247 (`tools/huella_blanda`:
  empresa, título y municipio en 30 días). Se cruza al llegar y, cada día tras la pasada (programador, RF-14.8), las
  de los últimos 30 días que aún no casan: el catálogo suele traerla más tarde que la alerta. Mientras la del
  catálogo siga abierta, la suya no se ve ni se puntúa (la regla de repetidas de hoy, `VIGENTE`); ve la del catálogo
  con «De tu alerta de <portal>», y la candidatura se prepara sobre ella, con las reglas del catálogo (D-170). Si la
  del catálogo se cierra, vuelve la suya. El cruce exacto con Indeed y LinkedIn llega cuando el 5b los abra; antes,
  solo por huella con las demás fuentes.
- **Ver y puntuar** (`tools/buscar_ofertas.py`, `static/ofertas.*`): pasan los filtros de «Qué buscas» como las del
  catálogo, no la regla de las añadidas (RF-10.6g); sin dato, sector, familia y nivel dejan pasar (regla de hoy). Se
  puntúan como «lo que Horma puntúa sola» (RF-17.11 y 17.12; sin la 017, los topes de RF-10.9c). Vigencia: se
  cierran a los 30 días sin volver a llegar y se borran 30 días después si no tienen candidatura (D-249, RF-14.19).
- **Pantalla:** en Ofertas, la marca «De tu alerta de <portal>», «Mostrar: De mis alertas (N)» tras «Añadidas por
  mí», y en el detalle «Sin enlace: búscala en <portal> por su título» cuando falta. «Preparar candidatura» pide el
  texto (D-170, sin leer el portal) y el texto pegado pasa por `procesar_oferta`, como «Por texto». En
  Configuración, «Tu dirección de Horma»: crear, ver y copiar (RF-11.36i); el bloque B (T17) la reutiliza en «Horma
  envía por ti».
- **Reenvío guiado** (D-309, RF-11.36j; `static/configuracion.*`, `textos.js`): bajo la dirección, «Trae tus
  alertas», con una pestaña por portal y los pasos con capturas: en Indeed, crear la alerta con la dirección de Horma;
  en LinkedIn e InfoJobs, que escriben al correo de la cuenta, un filtro de reenvío en Gmail o una regla en Outlook.
  Capturas en `static/img/alertas/` (WebP, con texto alternativo, legibles a 390 px). Las saca Mar de sus cuentas
  (T54a) y se tapa todo dato personal antes de subirlas: el repo no guarda datos de una persona real. Estado por
  portal, sin tabla nueva: primera y última llegada, de sus ofertas con `alerta_portal`. El aviso «Ya llega tu
  alerta de <portal>», una sola vez, con `avisos_vistos` (clave `alerta_llega_<portal>`), al abrir Horma.
- **Avisos y límites:** alerta reconocida sin ofertas, aviso a la administradora con portal, fecha y tamaño, sin
  datos personales (RF-11.36h); más de 200 ofertas de alertas al día por usuaria, las demás se descartan y se avisa.
- **Política de privacidad** (RF-15.21): versión nueva con un párrafo de las alertas.
  El de los signos del dictado va antes, en la versión única del paso 7 (D-311, D-321; T40): al terminar de dictar, el modelo de IA pone los signos a lo dictado, sin nombre
  ni contacto y sin cambiar ninguna palabra (spec 016, RF-16.24b).
- **Simple primero, descartado:** pasar cada oferta por `analizador-oferta` (D-307: unos 1,2 USD por pase con tres
  alertas al día [E], y en el gratuito se acaba el tope en una semana); un lector con modelo (D-194 lo descarta);
  una tabla de ofertas de alerta aparte (las propias ya tienen RLS y pantalla); «Conectar mi correo» con Gmail u
  Outlook (D-309: entra en su buzón y Google pide una evaluación de seguridad anual de pago; aparcado hasta que
  haya usuarias).

## Producción (bloque V; `system.md`, Despliegue)
- Cada tarea programada es una función idempotente en el programador del worker (RF-14.8), con el cerrojo de las
  periódicas de la 018 (RF-18.5): con cinco `worker`, corre una sola vez por turno. Un solo camino, el mismo en local
  y en el servidor: sin script de Windows para la tanda (D-261).
- Nada en disco: PDF, capturas y correos, en Postgres.
- Correo por aviso web (SNS → `POST /api/correo/entrante`), no por un proceso que escucha.
- El navegador, en su contenedor, pide el trabajo a la API: en local, junto al worker; en producción, en el mismo
  servidor que el resto de Horma (D-256 y D-264).
- La tanda a su hora y las tareas cada pocos minutos no cuestan nada más: las lleva el `worker` del servidor (D-264).

## Costes
| Concepto | Coste |
|---|---|
| Responder un formulario (modelo pequeño) | ~0,002 USD [E] |
| Clasificar un correo (modelo pequeño) | ~0,002 USD [E] |
| Navegador con pasos fijos | 0 USD de modelo |
| Por envío, con su candidatura | ~0,13-0,19 USD (F3) |
| Eval `formulario` (real, ~30 casos) | 🛑 ~0,1-0,3 USD por pasada [E]; estimación antes |
| Eval `respuestas` (real, 30 casos y los nuevos; con el paso 10, D-355) | 🛑 ~0,1-0,2 USD por pasada [E]; estimación antes |
| Dominio | ~10-15 € al año |
| SES y S3 | Céntimos: 0,10 USD por 1.000 correos recibidos [L] |
| Alertas: leer y guardar (bloque I) | 0 USD: código, sin modelo (D-307) |
| Alertas: puntuarlas | Lo de cualquier oferta del catálogo, dentro de «lo que Horma puntúa sola» de la usuaria |
| Bloque I, construirlo | 0 USD: sin evals reales; la medida de RF-11.36g es código |

Tres envíos al día caben en 1 USD, pero compiten con puntuar ofertas (RES-06; los topes, en el paso 8).

## Sin verificar
- Que SES reciba correo hoy en `eu-west-1`: lo hacía al lanzarse; la tabla de regiones vigente no se leyó. Si no, otra
  región de la UE.
- Entregabilidad de las copias de SES en Gmail y Outlook: se prueba en el bloque G.
- Si la imagen `ingestor-navegador` de la 014 sirve para el envío.
- El coste real de los evals, hasta medirlo.
- Que la notificación de SES traiga el veredicto DMARC también en la ruta de S3 (local): si no, se lee la cabecera
  `Authentication-Results` que añade SES. Se comprueba en T35 con un correo real.
- Que los lectores sigan valiendo cuando el portal cambie el diseño del correo: lo avisa RF-11.36h.

# Parte 3 · Bloque J · Canal de Teamtailor sobre una copia (rama `canal-teamtailor`; RF-11.37 a 11.42)

Carril A, ~2 días de Sonnet [E]. Sin migración, sin modelo real y sin dependencias nuevas.

| Requisito | Dónde |
|---|---|
| RF-11.37 a 11.37c | `scripts/grabar_formulario.py` (Playwright) y su parte pura, `horma/tools/esqueleto_formulario.py` |
| RF-11.37d y 11.38 | `web/portal_prueba/teamtailor.py`; `portal_prueba/rutas.py`: `/_portal-prueba/teamtailor/{variante}` |
| RF-11.39 | `tools/leer_formulario.py`, ampliado si la copia lo pide (botones de opción, etiqueta que envuelve) y con un mapa «nombre interno → campo fijo» por portal |
| RF-11.40 | `navegador_envio/pasos/comun.py` (lo que hoy tiene `mentira.py`: página, captcha, rellenar) y `pasos/teamtailor.py` |
| RF-11.41 y 11.41b | `tools/resolver_destino.py` (parámetro `fuente`); `web/services/aplicar.py`, `envios.py` y `portales.py`; `repositories/`; `textos.js` |
| RF-11.42 | `web/canales/guardia.py` (`PORTALES_REALES`, vacía); `navegador_envio/__init__.py` |

- **Grabar, en dos tiempos.** Primero el esqueleto, con tests sobre páginas inventadas: recorre el HTML y devuelve solo lo
  de una lista de lo permitido; lo que no está en ella no sale. Después, una única ejecución de
  `scripts/grabar_formulario.py <url>`: lee `robots.txt`, abre la página con Chromium y `User-Agent` de Horma, corta lo que
  no sea `GET`, pulsa como mucho el botón que muestra el formulario e imprime el esqueleto. La página vive solo en memoria.
  La vacante se elige antes, en la lista pública de `career.teamtailor.com`.
- **La copia** se escribe a mano a partir del esqueleto: mismos campos, tipos y orden; textos inventados.
- **Elegir canal:** `portal_de(oferta)` devuelve `teamtailor` o `mentira` y sale de ahí a los cinco sitios que hoy lo llevan
  escrito. La dirección sigue empezando por `PORTAL` (`http://portal.prueba/_portal-prueba/`, que no resuelve): el guardia
  de RT-20 no se afloja. `HORMA_PORTAL_PRUEBA` elige la variante en los dos.
- **El contenedor** elige sus pasos por la dirección del paso, y solo admite las de `PORTAL`.
- **Dominios propios:** el nombre de la fuente se añade a las consultas que ya traen la dirección (`listado`,
  `vigencia_para_redactar` y `urls_catalogo`).
- **CI:** un paso en `calidad` pasa las pruebas del navegador con el Chrome del ejecutor (`HORMA_CHROMIUM_CANAL=chrome uv run
  --with playwright pytest …`), ~1 min [E]. Hoy se saltan. Nada de Docker en el PC de Mar.
- **Cruces:** `textos.js` y `aplicar.py` los tocan también el cobro y las alertas (A): va después, en el mismo carril.
  `ci.yml`, avisar a la coordinadora.
- **Descartado:** guardar la página entera (textos y marca ajenos; D-429 y D-237); un lector genérico con IA (frágil y
  caro); una lista de dominios de empresa en `portales.json` (la fuente ya lo sabe); la API de Teamtailor (pide la clave de
  cada empresa).

**Costes:** construirlo, 0 USD (proveedor simulado) y 0 € al mes. Al usarlo, lo de cualquier envío de prueba: ~0,13-0,19 USD
con su candidatura, dentro del tope diario.

**Qué queda para el envío real** (PRD, paso 10): «sí» del abogado (DEP-04), evaluación de impacto (DEP-03), OK de Mar, añadir
Teamtailor a `PORTALES_REALES`, sus pasos contra la dirección real, reconocer su «gracias», vigilar el formulario real y el
ensayo con ella. Además, **decidir qué hacer con la subida:** el CV sale hacia el portal al elegirlo, antes de pulsar y
del último «¿sigo?» (parar o apagado general).

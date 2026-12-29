---
type: clarifications
title: privacidad y cuenta — Aclaraciones
description: Decisiones que sostienen la spec 015 (paso 4 del PRD, privacidad y cuenta) — F9-D1 a D8, D-039, D-262, D-264 y las tres de Mar del 7-dic (nombre al subir, quitar y enseñar lo delicado, 30 días de gracia) —, el inventario comprobado en el código, los nueve hallazgos de F9 con su requisito y los supuestos de Opus. Firmada el 7-dic.
tags: [clarify, rgpd, privacidad, cuenta, configuracion]
status: active
sources: [../prd.md, ../constitution.md, ../system.md, ../013-calidad-cv-carta/spec.md, ../018-despliegue/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# privacidad y cuenta — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en el informe F9 (`docs/investigacion/f9-rgpd.md`), documentos de trabajo fuera
del repo. Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| F7-D7 | Quitar nombre, correo y teléfono antes del modelo, en la puerta única; publicar subencargados y «no entrenamos» |
| F9-D1 | Evaluación de impacto completa en Gestiona RGPD antes de usuarias reales (DEP-03; 14 a 16-dic, D-066) |
| F9-D3 | Fecha de nacimiento, nacionalidad y tipo de permiso: «usar y borrar» de fábrica; «guardar», solo si ella lo activa en Configuración (llega con el paso 7) |
| F9-D8 | Derechos y plazos: botones (borrar cuenta, descargar mis datos, borrar candidatura) y limpieza automática con los plazos del apartado 3 de F9 |
| D-039 | El contacto vive en Perfil, aparte del perfil que leen los agentes; el código lo pone en el PDF y nunca llega al modelo (RF-13.24 y 13.25) |
| D-221 | Todo vale con usuarias reales y cobrando |
| D-261 | El paso 4 se prueba ya en producción, en el servidor |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado |
| D-264 y D-365 | Horma en un servidor propio, en Netcup (Alemania); copias cifradas 14 días en otra empresa (OVH, en la UE); los CV siguen en disco |
| F17, apartado 5 | Borrar y descargar recorren por código todas las tablas con dueña, con un test que falla si una tabla nueva no está cubierta. La 011 (T11), la 016 y la 017 no llevan tarea propia de borrar |

## Decisiones de Mar del 7-dic (con AskUserQuestion)
| # | Pregunta | Elegida | Alternativas descartadas |
|---|---|---|---|
| 1 | Cómo sabe Horma su nombre para quitarlo antes del modelo | **A · Se pide al subir el primer CV, prellenado con el nombre de su cuenta de Google** (0 €; el método más fiable) | B · adivinarlo de las primeras líneas del CV (falla si el CV empieza de otra forma); C · detector de nombres en el servidor (confunde empresas y lugares) |
| 2 | Datos delicados del CV (art. 9, estado civil, hijos, fecha de nacimiento, nacionalidad, DNI) | **A · El código quita esas líneas antes del modelo y se las enseña en Perfil** (0 €; puede quitar alguna línea útil de más, que ella ve) | B · preguntar línea a línea antes de seguir (un paso más y más pantalla); C · solo avisar (deja abierto el hallazgo 4 y no cumple la puerta) |
| 3 | «Borrar mi cuenta»: al momento o con plazo | **C · 30 días de gracia:** la cuenta se cierra al momento y se borra a los 30 días; si entra antes, puede recuperarla. Del todo, también de las copias, a los 44 días | A · al momento (sin vuelta atrás); B · 14 días de gracia |

## Inventario comprobado en el código
Sobre `main` del 7-dic (`053a3fc`). Rutas relativas a `horma/`.

| Qué | En el código | Qué implica |
|---|---|---|
| 16 tablas con `usuaria_id`, todas con RLS, más `usuarias` | Migraciones 0001 a 0045 | El registro de tablas con dueña sale de aquí; el test lo compara con la base (RF-15.15) |
| `llm_llamadas` sin RLS ni dueña; `tarea_id` sin clave ajena | Migración 0001 | Hallazgo 5: nadie salvo los agregados debe leerla (RF-15.24) |
| Tablas del checkpointer de LangGraph sin RLS; hilo `candidatura-<id>`; una conexión fija por proceso | Migración 0008; `web/checkpointer.py` | Hallazgo 5: RLS por el hilo y conexión con la usuaria puesta (RF-15.23) |
| 12 claves ajenas a `usuarias` sin `ON DELETE CASCADE` | Migraciones 0001, 0002, 0003 y 0006 | El borrado no puede fiarse de la cascada: recorre el registro (RF-15.12) |
| `Perfil.nombre` lo saca el modelo del CV | `schemas/perfil.py:129`; flujo `perfilar` | El nombre pasa al contacto y sale del perfil que leen los agentes (RF-15.2) |
| Contacto en `usuarias.contacto` (correo, teléfono, ciudad, LinkedIn), con RLS | Migración 0045; `web/repositories/contacto.py` | El nombre se guarda ahí también |
| Google con `openid email`; el correo solo prellena el contacto | `web/auth/identidad.py:43` | Se añade `profile` para prellenar el nombre |
| La sesión guarda el `sub` de Google para ver si es administradora | `web/routers/auth.py:35`; `web/auth/sesion.py:23` | Hallazgo 6 (cookie firmada, no cifrada): fuera el `sub` (RF-15.25) |
| Cualquier cuenta de Google crea una usuaria al entrar | `obtener_o_crear_usuaria`, `web/routers/auth.py:30` | Al desplegar (018, semana 2), cualquiera podría entrar: entrada cerrada (RF-15.1) |
| El filtro de datos sensibles actúa después del modelo | `flows/perfilar.py:290` (`quitar_sensibles`) | Hallazgo 4: filtro previo (RF-15.5); el de después se queda como segunda barrera |
| La puerta única serializa la entrada a JSON y la manda | `llm/gateway.py:63-125` (`completar`) | Ahí se ponen y se quitan los marcadores (RF-15.4) |
| Borrar un CV rehace el perfil; quedan versiones anteriores y citas | `web/services/cv.py:273`; `web/repositories/perfiles.py` | Hallazgo 3 (RF-15.13) |
| No hay borrar candidatura | `web/routers/candidaturas.py` | Hallazgo 2 (RF-15.14) |
| «Exportar» un caso de nota, para cualquier usuaria | `web/routers/recomendaciones.py:154` | Hallazgo 9 (RF-15.27) |
| `--traza` escribe cada paso en disco | `cli.py:192` | Hallazgo 9 (RF-15.27) |
| CV originales en el volumen `horma_archivos` | `web/services/cv.py:35` (`carpeta()`) | Borrar y descargar los alcanzan; entran en la copia de 14 días (D-264) |

## Los nueve hallazgos de F9 (apartado 3) y dónde se cierran
| # | Hallazgo | Requisito |
|---|---|---|
| 1 | Ningún texto legal en la web | RF-15.19 a 15.22 |
| 2 | No hay borrar la cuenta, descargar ni borrar una candidatura | RF-15.8 a 15.12, 15.14 |
| 3 | Borrar un CV no borra lo derivado | RF-15.13 |
| 4 | El CV va entero al modelo; el filtro del art. 9 actúa después | RF-15.2 a 15.7 |
| 5 | Puntos de control de LangGraph y `llm_llamadas` sin RLS | RF-15.23, 15.24 |
| 6 | La cookie de sesión lleva el `sub` | RF-15.25 |
| 7 | Sin plazos ni limpieza de llamadas, tareas, importaciones y registros | RF-15.26 |
| 8 | `revision-lineas-rojas.md` solo lista a Apify | RF-15.28 |
| 9 | `--traza` y `exportar` con datos reales | RF-15.27 |

## Supuestos de Opus (sin pregunta; corrígelos al firmar)
Consecuencias técnicas con una sola salida razonable (D-262). Todas valen con usuarias y cobrando (D-221).
- **Entrada cerrada hasta el paso 9:** hoy cualquiera con cuenta de Google entra. Hasta abrir, solo entran las
  administradoras y una lista de pruebas. Es pequeño y, si la 015 no está fusionada al desplegar, se adelanta a la
  018 (T02).
- **Marcadores, no borrado:** la puerta única cambia nombre, correo, teléfono, enlaces y dirección por marcadores
  (`[NOMBRE]`, `[CORREO_1]`…) y los repone en la salida. Así las citas siguen casando con el CV (RT-08) y nada se rompe
  si el modelo copia un marcador. También se tapan correos, teléfonos y enlaces de terceras (referencias).
- **Su nombre se tapa entero, con sus apellidos sueltos y en cualquier forma** (mayúsculas, sin tildes). El nombre de
  pila solo, únicamente junto a un apellido o en la cabecera: «Mar» suelto rompería «Mar Menor». La ciudad no se tapa:
  hace falta para la distancia a las ofertas.
- **El filtro del art. 9 es una lista de palabras y patrones, por líneas**, en un módulo propio y con tests. Se aplica
  al CV y a los textos libres que ella escribe y van al modelo. Si quita una línea útil, ella la reescribe sin el dato
  delicado (lo que escribe pasa por el mismo filtro).
- *(Cambiado por D-336 y D-343, bloque O: el archivo se borra al leerlo y solo se guarda, cifrado, con su
  consentimiento explícito; la línea roja lleva esa excepción.)* **El archivo original del CV se conserva** (ella lo ve y lo borra cuando quiera); su texto guardado y todo lo
  derivado van sin esas líneas. Por eso el aviso dice «no los usamos» y no «no los guardamos». **Tensión con la línea
  roja** («las del art. 9 nunca se guardan»): va a la asesoría como ampliación de la pregunta 7 de F9.
- **30 días de gracia:** al pedir el borrado, la sesión se cierra, se cancelan sus tareas pendientes y Horma deja de
  tratar sus datos (ni tareas, ni notas de ofertas nuevas, ni alertas, ni envíos). Si entra en esos días, elige
  «Recuperar mi cuenta» o «Seguir con el borrado»; no se recupera sola.
- **Tras borrar no se bloquea nada suyo** (art. 32 LOPDGDD): Horma no tiene obligación legal que lo pida. Queda una
  línea sin datos personales («cuenta n.º X borrada el día Y») para demostrar que se cumplió. Va a la asesoría
  (pregunta 13 de F9).
- **Descarga en un ZIP, al momento:** `datos.json` con cada tabla con dueña (también notas, explicaciones e
  inferencias, art. 15), sus CV originales (D-336: solo los que pidió guardar, RF-15.8) y un `LEEME.txt`. Sin los puntos de control de LangGraph (copia técnica de
  lo que ya está en sus candidaturas) ni los PDF: cada uno se descarga desde su candidatura.
- **Inactividad (F9-D8):** 12 meses sin entrar → aviso al correo de su contacto → si no entra en un mes, se borra.
  El aviso sale por el canal de correo del paso 7 (SES, spec 011, bloque G); hasta entonces la tarea solo anota a
  quién avisaría. No hay usuarias reales antes del paso 9.
- **Consentimientos:** en este paso se construye el mecanismo (qué texto, qué versión, cuándo se dio y cuándo se
  retiró) y la lista en Configuración. Los primeros que lo usan son los de los pasos 6 y 7. La política no se
  «consiente»: se registra qué versión vio y cuándo.
- **Ajustes de comodidad** (tú o usted, nombre en las cartas, género de los puestos, avisos, consumo): no entran en
  este paso; siguen en `mejoras-futuras.md`. Configuración nace solo con lo legal.
- **«Borrar esta candidatura», en la candidatura** y no en Configuración (F9-D8 decía Configuración): es donde se
  busca. Cambia el sitio, no lo que hace.
- **Datos de la responsable** (nombre, correo, domicilio; LSSI, art. 10), en ajustes del servidor. Mientras falten,
  la entrada no se abre. Qué datos de Mar deben salir, pregunta 8 de F9.
- **Edad mínima, 16 años**, declarada al entrar (pregunta 13 de F9).
- **Plazos:** `llm_llamadas`, 12 meses; tareas e importaciones terminadas, 90 días (la 017 necesita el mes);
  registro de accesos de Caddy, 30 días (`roll_keep_for`); la API, sin registro de accesos propio en producción.
- **`llm_llamadas`:** la conexión de la app solo inserta; `/costes` y las alertas leen agregados por funciones de la
  base, sin identificadores.
- **Puntos de control:** RLS por el hilo (`candidatura-<id>` de una candidatura suya). La conexión del checkpointer
  se abre por tarea con la usuaria puesta, como `sesion_de`.
- **Cookie:** guarda solo el número interno; ser administradora se mira en la base (su `google_sub`) en cada
  petición de administración.
- **«Exportar» y `--traza`:** solo administradoras y solo con sus datos; escriben en `.local/` (ignorada por git) con
  una marca «datos reales»; la CI falla si un archivo con esa marca entra en el repo.
- **Sentry y el servicio de aviso** (018) entran en la página de subencargados y en `revision-lineas-rojas.md`.
- **WireGuard** (018, D-328) no añade subencargado: es software propio en el servidor, sin tercero que coordine la red
  (sustituye a Tailscale y a D-305). La herramienta de la traza por candidatura (D-298; tras la prueba con las cinco personas, D-355) sí entrará si es un
  servicio de fuera.
- **Datos de la responsable (T02, 7-dic):** son cuatro ajustes (`HORMA_RESPONSABLE_NOMBRE`, `_NIF`, `_DOMICILIO`, `_CORREO`);
  la entrada solo se abre con `HORMA_ENTRADA=abierta` y los cuatro rellenos. La lista de pruebas son correos verificados
  de Google, sin distinguir mayúsculas. Cerrada, la cuenta ajena ve una página 403 y no se crea usuaria.

## Supuestos de la construcción (8-dic)
- **Sin canal de correo, el aviso de inactividad (T19) solo se anota:** la cuenta se borra a los 13 meses (RF-15.16, «sin correo»).
- **Borrar el último CV borra también las versiones del perfil hechas con él (T17):** el test del paso 8 que las conservaba se ajustó a RF-15.13.
- **T21:** la política vigente es la `2026-12-08` (`web/legal.py`); quien entra por primera vez ya la ha visto; la página de proveedores solo lista a los que hoy reciben datos (Stripe y SES se añaden al contratarlos); el país de Google y Apify no consta, no se afirma.
- **Respuestas de Mar (8-dic, 18:31):** (1) inactividad sin correo: se acepta el supuesto de T19 (solo se anota; borrado a los 13 meses). (2) País de Google y Apify en la página de proveedores: antes del paso 9; se mira en la revisión de proveedores y en la consulta legal previa al paso 9.

## Sin comprobar
- Que Google dé el nombre con el alcance `profile` sin pedir verificación de la app (es un alcance no sensible).
- Cuántas líneas útiles quita de más el filtro del art. 9 en los CV de prueba (se mide en T05).
- Cuánto baja la calidad del perfil con los marcadores (se mide con el eval `perfil` en T07).
- Los textos legales los revisa la asesoría (DEP-04) antes del paso 9; aquí van los borradores de F9, apartado 11.

## «Baja por…» en el CV (10-dic; T23)

- **D-322 (Mar, 19:34):** «Cambiar el motivo (Recomendado)». Al subir el CV, «baja por …» pasa a «Periodo cubierto», con
  las fechas y el resto de la línea (RF-15.5 y RF-9.1d). No limpia los CV ya subidos.
- **Supuestos (11-dic, al construir):** al empezar una frase vale cualquier motivo; a media frase, solo los de salud,
  para no cambiar funciones del puesto («gestión de bajas por enfermedad», «tasa de baja por impago»). Entran
  también «baja médica» y «baja de maternidad o paternidad», que antes quitaban la línea con sus fechas. Si las
  fechas van en otra línea, solo cuenta el periodo que el modelo dé como actividad «Periodo cubierto».

## Bloque N · Correo con tus ofertas nuevas (D-324, (2); 11-dic)
**Decisiones:** D-324 (el correo entra antes de usuarias, tras el paso 7), D-362 (en el carril B), D-274 (tope de lo que
Horma puntúa sola, 0,10 USD al día con pase), D-287 (el gratuito no puntúa solo) y D-180 (correo con SES en Irlanda).
Evidencia: informe F22, hueco 5 (RadarJobs manda 3 ofertas a la semana gratis; Jobhook avisa en su app).

**Supuestos (D-262):**
- **Con consentimiento** (`correo_ofertas`), no por interés legítimo: es un correo periódico que ella no pide en cada
  caso; con consentimiento, la baja es retirarlo (RF-15.18) y vale igual cobrando.
- **Al correo de contacto** de Perfil (RF-13.24), el mismo de las copias del envío (RF-11.2c), no al de Google.
- **Hora fija:** lunes a las 8:00 o cada día a las 8:00 (Madrid). Descartado elegir día y hora: un ajuste más que
  nadie ha pedido.
- **Hasta 10 ofertas, de nota 50 o más** (Compatible o Muy compatible): una lista corta que se lee en el móvil; las
  peores no traen a nadie de vuelta.
- **«Sin repetir»:** entran las analizadas desde el correo anterior y se recuerdan las ya enviadas (las últimas 1.000,
  en los ajustes de la usuaria). La fecha sola no basta: con la de llegada se perderían las que se analizan después
  de las 8:00; con la de análisis, un nuevo análisis las repetiría. Sigue sin haber tabla nueva.
- **Sin modelo al escribirlo:** texto fijo y los datos de cada oferta; puntuar es lo único que gasta, dentro de un
  tope que ya existe.
- **Rebote o queja → se apaga:** cuidar la reputación del remitente que comparten todos los correos de Horma.
- **Sale aunque el envío siga en prueba (RF-15.34; matiza RT-20, como S20 de la 019):** RT-20 protege a las empresas
  y a terceras, no a ella. Con `HORMA_ENVIO_MODO` en `prueba`, como seguirá en el paso 9 hasta el «sí» del abogado
  (D-334), el correo no llegaría a las cinco personas. Regla propia en el guardia: solo su correo de contacto y solo
  con el consentimiento vigente. Descartado meterlas en la lista de pruebas: solo vale mientras dure la prueba (D-221).

**Supuestos de la construcción (29-dic):**
- **Cuentan desde que se enciende:** las ofertas anteriores no se mandan. Sin correo de contacto, no se envía.
- **Sin las ofertas que la usuaria añadió:** no son nuevas para ella.
- **Puntuar antes de enviar** es una tarea del `worker` (`puntuar_correo`, una por envío), con el margen de lo que
  Horma hace sola; sin margen o si falla, van sin nota.
- **El registro del envío** (usuaria, número y resultado) va al registro del `worker`, sin contenido ni dirección.
- **La baja es un toque:** el enlace del correo da de baja al abrirlo; el de la cabecera, con su `POST`.

**Texto para la política (T28; la versión la sube el PR de las alertas, D-311).** Apartado nuevo, tras «Si pides que
te avisemos»:

> **Si pides el correo con tus ofertas.** Si lo enciendes en «Cuenta», te escribimos cada semana o cada día a tu correo
> de contacto con las ofertas nuevas que cumplen «Qué buscas», con tu consentimiento. Lleva los datos de cada oferta y,
> si la tiene, su compatibilidad; nunca tu CV ni tu perfil. Guardamos cada cuánto lo quieres, la fecha del último y qué
> ofertas te han llegado ya, para no repetirlas. Puedes darte de baja desde cualquiera de los correos o en «Cuenta». Si
> un correo vuelve o lo marcas como no deseado, lo apagamos. Lo envía Amazon, en Irlanda.

En «Quién más los ve»: «…y, para el correo de tu dirección de Horma y el de tus ofertas, Amazon (en Irlanda)»; lo
mismo en la fila de Amazon de `proveedores.html`.

## T30: «estar de baja» sin motivo (D-333, 11-dic)
**Supuestos (D-262):**
- Solo la baja contada en primera persona: «sustituí a quien estaba de baja», «las solicitudes de baja» o «di de baja a
  un cliente» son trabajo y no se tocan.
- En el CV, la línea se queda y la expresión pasa a «Periodo cubierto», como en D-322.

## Bloque O · El archivo original del CV (D-336; 11-dic)
**Decisión de Mar (16:27, por la coordinadora):** «B reforzada (Recomendado)»: se borra al leerlo y solo se guarda,
cifrado, con una casilla aparte y sin marcar. Evidencia: informe F25, apartado 2.2 bis.

**D-339 (18:16):** «A · Mantenerla con excepción (Recomendado)»: la copia automática de OVH se mantiene aunque lleve
la clave; «fuera de las copias» son las de la base y los documentos. *(Sin objeto desde D-365, 13-dic: el servidor va a
Netcup, que no hace copia automática.)*

**D-343 (19:29):** «A · Anotar la excepción (Recomendado)»: la constitución y RT-09 dicen que las del art. 9 nunca se
guardan, salvo el archivo original que ella pide guardar, cifrado y con consentimiento explícito (art. 9.2 a), que
nunca llega al modelo. La revisión de líneas rojas se rehace y se firma en el paso 9.

**D-353 (12-dic; cambia D-336 y D-340):** la casilla pasa a ser una pregunta tras leer el documento, con alerta si hay
datos delicados, y las líneas quitadas dejan de guardarse. Motivo de Mar: borrar sin más es «poco práctico, porque la
gente querrá consultar a ver qué currículums ha subido». La lista de documentos, con su nombre, su fecha y su texto, se queda
siempre, guarde o no el original.
- **Se pregunta siempre, no solo si se detecta algo:** el filtro falla a veces (T23 y T30) y no ve fotos ni escaneos; el
  consentimiento hace falta en cualquier variante que guarde el archivo (F25, 2.2 bis, conclusión 3).
- **«No llega a la IA», no «no llega al servidor»:** el archivo se lee en el servidor. El filtro es código, no un
  agente: un agente tendría que mandar esos datos al proveedor del modelo.
- **Se elige sobre el archivo entero:** quitar una línea de un PDF no es fiable (F25, 2.2 bis, conclusión 6). Del texto,
  esas líneas se quitan siempre.
- **Las líneas quitadas se guardaban en claro** (`cv_archivos.lineas_quitadas`, migración 0051, T05), contra la línea roja
  del art. 9: se dejan de escribir y se vacían (T35). La entrevista ya lo hacía bien (016, plan).

**Supuestos (D-262):**
- **La pregunta, en cada subida;** el consentimiento se registra una vez y se retira en «Cuenta». Vale para los archivos
  de la subida en que se contesta. Con varios, una sola respuesta para todos: el que no quiera, «Borrar el original».
- **El archivo espera en el navegador, no en el servidor:** al decir que sí, la página lo vuelve a mandar y Horma
  comprueba con la huella que es el mismo. Sin copia temporal no hay nada que limpiar si ella se va.
- **Orden:** si Horma duda entre CV y carta (RF-10.18e), primero esa pregunta; la del original, al final.
- **La columna `lineas_quitadas` se queda, vacía,** para poder volver a la versión anterior (RF-18.13); se quita en una
  posterior.
- **Cartas incluidas:** también pueden llevar datos delicados.
- **Volver a subir el mismo archivo y decir que sí** añade el original al documento que ya está: sin esto no habría
  forma de guardarlo después sin borrar y rehacer el perfil.
- **La clave de cada archivo, envuelta, en una columna de `cv_archivos`;** el archivo cifrado, en el volumen de hoy.
  Con Fernet, que ya se usa (`web/cifrado.py`). Descartado un gestor de claves externo: ~1 día más (F25, 2.2 bis).
- **«Al cerrar la cuenta» = al borrarla del todo** (30 días, RF-15.11): recuperar la cuenta devuelve todo como estaba.
- **Los originales de hoy se borran, no se cifran:** nadie ha consentido guardarlos. Mar puede volver a subirlos.
- **La huella** es dato suyo: va en «Descargar mis datos» y se borra con el documento.
- **Sin modelo y sin gasto:** 0 USD.

**Supuestos de la revisión (11-dic, D-262):**
- **`ruta` sigue sin nulos (RF-18.13):** sin original lleva un nombre que no existe en disco; si se vuelve a la
  versión anterior, «Ver» da 404 en vez de fallar. `tiene_original` es «hay `clave_envuelta`». Que admita nulo, en una
  versión posterior.
- **Hasta la purga, los originales de antes cuentan como «sin original»:** no se sirven en claro; Mar ve su texto,
  como verá después. La purga va donde estén: su Horma local o, si el bloque llega tras la mudanza (018, T18),
  producción.
- **Los textos nuevos:** los de la pregunta (RF-15.37), «No hemos podido guardar el
  archivo original; tu documento se ha leído bien.» y, en «Tus consentimientos», «Guardar el archivo original de tus
  documentos».
- **La política, de una vez:** si el paso 7 no ha cerrado, el bloque O entra en su versión única (D-311, como D-321);
  si no, versión nueva.
- **`HORMA_CLAVE_DATOS`, en `.env.produccion.example`:** hoy falta; sin ella, producción leería los CV y no guardaría
  ningún original. Se añade en la 018 (T15), con clave nueva en producción (D-344). `copia.sh` no la lleva (hoy
  tampoco); un test lo fija.
- **Sin caché:** los originales descifrados salen con `Cache-Control: private, no-store`, como las páginas en imagen.

**Supuestos de la construcción (12-dic, D-262):**
- **Frases partidas (T37):** un salto de línea seguido de minúscula, o tras «por», «de» o «debido a», es la misma
  frase. Puede quitar de más si la línea siguiente no lleva puntuación; nunca de menos por ese motivo. Dado por bueno por Mar
  el 13-dic (~11:56): «si», a «¿Das por buenos los 8 supuestos del 12-dic, o cambio alguno?».
- **Guardar los originales tiene su propio límite de ritmo:** hasta 5 peticiones seguidas no gastan el de subir.
- **Hasta la purga, los documentos de antes no tienen huella:** volver a subir uno no sale como repetido, sino como
  nombre ya usado.
- **`PUT` repetido no rehace el archivo:** solo asegura el consentimiento.
- **Sin clave maestra o mal puesta,** `PUT` responde 503 con el aviso de RF-15.38 y no anota el consentimiento.
- **Si la clave maestra no abre un original guardado,** se trata como sin archivo (no hay «Ver» del original ni
  «Descargar»), «Ver» enseña el texto con «Esto es el texto que Horma ha leído.» (sin decir que no se guardó) y se
  puede borrar. `/api/cv` lo distingue: `tiene_original` y `original_legible`.
- **Retirar `cv_original`** retira también el dado con otra versión del texto: no quedan originales que amparar.
- **Con varios archivos, la pregunta va en plural** («¿Guardamos tus archivos originales?…») y ese es el texto que se
  anota: el singular con el botón «Guardar los originales» haría consentir un texto que no casa.
- **La ventana se titula «Tu archivo original»**, con «Cerrar»; la alerta va antes de la pregunta.
- **La purga, en dos pasos:** `python -m horma.web.services.purgar_originales` solo cuenta; con `--borrar`, borra. Los archivos sueltos de
  la carpeta, sin documento, se cuentan y no se tocan. Usa el propietario de la base: la app no ve a todas (RLS).

## Bloque P · Filtro ampliado y nombre de pila (F27: H1, H8 y resto de H10; 20-dic)
**Decisiones de Mar (15-dic), no se repreguntan:** D-366, los textos dicen «las que detectamos» y ampliar el filtro es arreglo de
un fallo (D-265, RF-15.5); D-367, el nombre de pila se tapa solo en saludo y firma, y los textos dicen «tu nombre completo».

**Medido el 20-dic** con funciones puras, sin modelo ni base, sobre `main` (`47ed18d2`) y un borrador de los patrones:

| Qué | Hoy | Con el borrador |
|---|---|---|
| Los 12 casos de F27 (H1) | pasan los 12 | 0 pasan (la fecha y el gentilicio sueltos, solo en la cabecera) |
| Otros 27 (etiquetas en inglés y catalán, «Soy ecuatoriana», «Delegada de personal»…) | pasan 24 | 0 pasan |
| 60 líneas útiles de oficio y estudios | el filtro quita 17; la segunda barrera, otras tantas | 2 y 1 |
| 2.592 líneas distintas de los evals | — | quita una más que hoy, y es delicada («Edad: 27 años») |
| Nombre de pila en saludo y firma, 16 casos | pasan 15 | 0 pasan; 11 que no deben taparse, intactos |

**Fallo nuevo, encontrado al medir:** las dos barreras borran oficios y estudios. Comprobado con `_limpiar_datos`: el perfil
pierde la experiencia «Profesora de Religión en primaria» y la titulación «Técnico Superior en Imagen para el Diagnóstico»
enteras, y al escribirlas a mano pasa lo mismo. Entra en este bloque (RF-15.45) porque ampliar el filtro sin corregirlo lo empeora.

**Supuestos (D-262):**
- **Sigue siendo código y por líneas.** Un modelo tendría que recibir el dato para quitarlo. Por frases, en vez de por líneas, se
  escaparía el motivo contado en la frase siguiente («Estuve de baja. Fue por ansiedad.»). Consecuencia: si una respuesta
  de la entrevista va en un solo párrafo, se quita entera, como hoy; ahora pasará algo más. Ella lo ve y la reescribe.
- **La cabecera** son las líneas hasta el primer apartado (como mucho 15 con texto) y el bloque «Datos personales». Fuera de ahí,
  una fecha suelta suele ser de un curso y «Italiano», un idioma. En una plantilla de dos columnas, el PDF puede dejar esos
  datos al final: se escapan (límite escrito).
- **La fecha suelta** cuenta si el año es de hace 16 o más (la edad mínima de Horma): la de una carta no se toca.
- **Permiso de trabajo y de residencia** se añaden a RF-15.5: la línea roja ya dice que nunca llegan al modelo (constitución;
  F9-D3) y hoy «Permiso de trabajo en vigor» pasa. «Permiso de conducir» y los permisos de trabajo en altura se quedan.
- **Delegada de personal y comité de empresa** cuentan como cargo sindical: no siempre lo son, pero lo dan a entender.
- **Un empleo en un sindicato, un partido o una entidad religiosa no se quita** («Administrativa en CCOO»): es trabajo, como ya pasaba con
  «Sindicato de Hostelería». Un cargo público sin el partido («Concejala de Cultura»), tampoco. *(Un voluntariado, sí cambia: D-387, abajo.)*
- **LGTBI quita la línea,** salvo en un voluntariado o un empleo, que se conservan con el texto neutro (D-387, abajo).
- **Etiquetas en inglés y en las lenguas cooficiales:** Horma ya admite CV en inglés. El resto del texto, solo en español.
- **Textos que ella escribe y hoy no pasan el filtro** (anexo de F27): la edición del perfil y las «ideas para medir logros». Los dos
  entran, porque RF-15.5 ya los incluía. No hay ninguna instrucción de retoque que ella escriba.
- **Nombre de pila:** con mayúscula, salvo tras «me llamo» o «mi nombre es», para no tapar «soy clara y directa». Un nombre
  compuesto ya se tapa hoy (su segunda parte cuenta como apellido). Un diminutivo («Luci») no se ve.
- **Sin migración, sin Docker y sin espera nueva:** 28.000 caracteres se filtran en unos 0,13 s con el borrador.
- **Lo ya guardado** no se limpia solo, como en T23 y T30: T47 cuenta qué cambiaría y Mar lo vuelve a subir. Con usuarias
  dentro, una ampliación posterior necesitará volver a filtrar lo guardado.

**Qué quita:** las excepciones sueltas de «personas con discapacidad» y los patrones que borraban líneas útiles (`practicante`,
`diagnóstico`, `afiliación`, `salud mental`, `madre de`, `nacida en`, DNI, NIE y pasaporte sin número), sustituidos por una sola
función; el criterio distinto de la segunda barrera para lo que viene de ella; y las promesas absolutas de los textos. Ninguna
tabla, pantalla ni agente: no hay ninguno que sobre por esto.

**Volver a medir el eval `perfil`** *(con un caso más, D-387, abajo)***:** la última pasada costó 0,41 USD (20 casos, 11-dic); tope, 0,6 USD, dentro del sobre del paso
(gastados 0,81 de 2,5; quedan reservados 0,5 para T22). **Ojo:** hoy el eval manda el texto sin pasar por el filtro, así que
repetirlo tal cual no mediría nada. Se cambia para que pase por `limpiar`, como en producción: así cambian 5 de los 20 casos (01,
02, 05, 06 y 16). Los demás evals no cambian de entrada: no se repiten.

### Voluntariados que revelan un dato delicado (D-387; 20-dic)
**Decisión de Mar (~13:10, por la coordinadora):** «si.», a «¿Quieres que Horma conserve el voluntariado, oculte a la IA el nombre de la entidad y deje
que la usuaria decida si sale en su CV?». La misma regla para religión, orientación, salud, política, sindicato y origen. Si no elige, sale el texto neutro.

**Firmado por Mar (20-dic, D-388, por la coordinadora):** la corrección, con el cambio en la línea roja, y los **empleos** en esas entidades: «A · Dejar el nombre
(Recomendado)». El nombre sale en el CV y la IA lo ve, porque trabajar en un sitio no dice lo que ella es y un empleo sin empresa pierde fuerza; solo si la entidad es
LGTBI se oculta a la IA y ella decide si sale. Descartado tratar todos los empleos como un voluntariado: colegios y hospitales religiosos saldrían sin nombre.

**Medido el 20-dic** (funciones puras, sin modelo; `main` en `2243d0d8`, y un borrador de las listas sobre `70031971`):

| Qué | Hoy | Con el borrador |
|---|---|---|
| 20 voluntariados que revelan algo | 19 llegan a la IA con su nombre, y la segunda barrera borra después 5 del perfil; 1 («LGTBIQA+») pierde la línea | 20 cambian y conservan la línea |
| 14 que deben quedarse (8 voluntariados corrientes, 6 empleos) | — | 14 iguales |
| Textos de `evals/` | — | ninguno cambia |
| 28.000 caracteres | — | 0,04 s |

El borrador dejó dos restos, que son casos de T48: las siglas «(AECC)» y el «30» de «M-30».

**Dónde se guarda el nombre y por qué ahí:** cifrado, con el contacto. Es donde ya vive lo que sale en su CV y la IA no ve; se borra con la cuenta, sale en la
descarga y no pide migración. Base legal: consentimiento explícito (art. 9.2 a; F25, fila 7 y apartado 2.2 bis): aparte, con su texto, registrado y tan fácil de
retirar como de dar. **Añade una segunda excepción a la línea roja del art. 9** (la primera, D-343), firmada en D-388.

**Supuestos (D-262):**
- **El nombre se escribe en el perfil, no se pregunta al subir.** Para ofrecerlo al subir habría que guardarlo antes de que elija. Así hay un solo sitio
  para poner, cambiar y quitar, y sirve igual para lo escrito a mano.
- **El permiso vale para el CV y la carta:** van juntos a la misma empresa, y que se contradigan sería raro.
- **Un solo consentimiento** para todos los nombres; «Quitar el nombre» del último no lo retira, como con los originales (RF-15.41).
- **Un borrador de candidatura ya hecho** no cambia solo: sale como «de una versión anterior de tu perfil», con «Volver a preparar» (RF-5.1f).
- **Si la IA cambia «una entidad social (1)» al escribir,** sale el texto neutro, nunca otro nombre. El redactor ya tiene la orden de copiar la empresa tal cual.
- **La copia de lo enviado se borra al retirar el permiso;** en el registro quedan la empresa, la fecha y las respuestas. El envío real no está encendido.
- **Un cargo** («Delegada sindical de CCOO», «Concejala de Podemos») sigue quitándose: no es un voluntariado (RF-15.44).

**Qué quita:** que un voluntariado LGTBI se borre entero, que otro acabe en «periodo cubierto» sin su texto, y el consejo de volver a escribirlo a mano.

**Hallazgo:** «Volver a leer» (D-314) manda a la IA el CV y la carta que ella ha editado sin pasar por el filtro. Incumple RF-15.5: entra en T44. Lo que ella
escriba ahí sobre sí misma («Discapacidad del 33 %») se queda guardado en su CV, con un aviso; qué hacer con eso no es de este bloque y lo decide Mar aparte.

**Política y evaluación de impacto:** cambian las dos. La política, con el apartado «Tus voluntariados» (RF-15.46), en la versión única del paso 7 (D-311) y
con el dosier ⚖️. La evaluación, antes de rellenarla en Gestiona RGPD: un tratamiento nuevo (el nombre de la entidad; consentimiento explícito), su plazo y
su medida.

**Eval `perfil`:** un caso más, 21 en total: ~0,43 USD (0,0207 por caso el 11-dic), dentro de los 0,6 de D-384. Los otros cinco casos que cambian son los
mismos. Escribir y probar los textos neutros no gasta.

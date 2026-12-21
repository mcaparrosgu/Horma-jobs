---
type: plan
title: privacidad y cuenta — Plan
description: Piezas, archivos, datos, ramas y costes de la spec 015 (paso 4 del PRD). Cuatro ramas — entrada cerrada, lo que llega al modelo, seguridad y plazos, y cuenta (borrar, descargar, Configuración y textos legales) —, sin proveedores nuevos, 0 € al mes y un sobre de 2,5 USD de modelo.
tags: [plan, rgpd, privacidad, cuenta, configuracion]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# privacidad y cuenta — Plan

Rutas relativas a `horma/`, del 7-dic (`053a3fc`). El paso 3 (carril A) y la 018 (carril B) tocan algunos de estos
archivos: se comprueban antes de tocar. Las tareas, en [tasks.md](./tasks.md).

**Simple primero. Descartado:** un detector de nombres con modelo propio (pregunta 1), un clasificador de datos
delicados con IA (los mandaría al modelo para quitarlos), cifrar columnas sueltas (la base ya no sale del servidor y
las copias van cifradas, D-264), un panel de consentimientos genérico (bastan tabla y lista), generar los PDF en la
descarga (cada uno se baja de su candidatura) y una librería de textos legales (borradores de F9, revisados por la
asesoría). Lo nuevo: dos módulos pequeños (marcadores y datos delicados), un registro de tablas con dueña, un
servicio de cuenta, tres tareas periódicas, una pantalla y tres páginas estáticas.

## Arquitectura
```
Sube tu CV ─> texto ─> datos_delicados.filtrar() ─> texto guardado (líneas quitadas: a la vista al subir, sin guardar; D-353)
Tarea del worker ─> contexto con su nombre y contacto ─> horma.llm.completar():
      entrada JSON ─> marcadores.tapar() ─> proveedor ─> salida ─> marcadores.reponer() ─> validar y citas (RT-08)
Configuración ─> cuenta.descargar()  ─> recorre REGISTRO ─> ZIP (datos.json + CV + LEEME.txt)
             └─> cuenta.pedir_baja() ─> cierra sesión, cancela tareas ─> 30 días ─> periódica `bajas` ─> cuenta.borrar()
Periódicas nuevas (con el cerrojo de la 018): `bajas`, `inactividad`, `plazos`
```

## Rama `entrada-cerrada` (E; RF-15.1)
Pequeña y aparte para fusionarla antes de desplegar (018, semana 2): sin ella, cualquier cuenta de Google entraría.
- `config.py`: `HORMA_ENTRADA` (`cerrada` de fábrica), `HORMA_CUENTAS_PRUEBA` (correos verificados de Google) y los
  datos de la responsable (`HORMA_RESPONSABLE_NOMBRE`, `_CORREO`, `_DOMICILIO`, `_NIF`).
- `web/routers/auth.py`: antes de `obtener_o_crear_usuaria`, si la entrada está cerrada y la cuenta no es
  administradora ni de prueba, a `/cerrado` (página estática, sin crear nada). Abrir exige los datos de la responsable.

## Rama `privacidad-modelo` (A; RF-15.2 a 15.7)
- **Nombre fuera del perfil:** `schemas/contacto.py` gana `nombre`; `schemas/perfil.py` pierde `nombre` (el prompt de
  `extractor_perfil` deja de pedirlo). Migración `s15_nombre`: copia `perfiles.datos->>'nombre'` al contacto si está
  vacío y lo quita de las versiones. `«Tu CV completo»`, los PDF y la carta toman el nombre del contacto
  (`web/services/pdf.py`, `web/services/candidaturas.py`).
- **Pedirlo al subir:** `web/auth/identidad.py` pide `openid email profile` y deja `name` para prellenar, como el
  correo. «Sube tu CV» (`static/perfil.js`) muestra el campo antes del primer CV; `POST /api/cv` lo exige si el
  contacto no tiene nombre.
- **Marcadores (`llm/marcadores.py`, nuevo):** `tapar(texto, datos) -> (texto, mapa)` y `reponer(objeto, mapa)`.
  Expresiones para correo, teléfono (España e internacional), enlaces (`http`, `www.`, `linkedin.com/…`) y dirección
  (vía y número: «C/», «Calle», «Avda.», «Plaza»… + número); su nombre y apellidos, normalizados (minúsculas, sin
  tildes) y como palabra entera; el nombre de pila suelto solo junto a un apellido. Marcadores numerados
  (`[CORREO_1]`), estables dentro de una llamada.
- **Puerta única (`llm/gateway.py`):** `completar()` tapa el JSON de entrada antes de `proveedor.generar` y repone en
  la salida antes de validar. Los datos de la usuaria llegan por una variable de contexto (`llm/contexto.py`) que pone
  el `worker` al tomar la tarea (`web/queue/worker.py`) y cualquier llamada síncrona de la API; sin usuaria (ingesta),
  solo se tapan los patrones genéricos. Las señales de RF-4.5 se miran sobre el texto ya tapado.
- **Datos delicados (`tools/datos_delicados.py`, nuevo):** `filtrar(texto) -> (texto, quitadas)`, por líneas, con una
  lista de palabras y patrones por categoría (p. ej. «discapacidad», «minusvalía», «religión», «afiliad[oa] a»,
  «sindicato», «estado civil», «casad[oa]», «hijos», «fecha de nacimiento», «nacionalidad», «DNI», NIE y pasaporte por
  forma). Se aplica en `web/services/cv.py` (`subir`, `subir_lote`) y en los textos libres que van al modelo
  (correcciones del perfil y de la nota; la lista exacta se saca con `grep` al construir). Migración `s15_nombre`
  añade `cv_archivos.lineas_quitadas jsonb`. *(D-353, bloque O: deja de escribirse y se vacía.)*
- **Perfil:** bloque plegado con las líneas quitadas (`static/perfil.js`, `static/textos.js`). *(D-353, bloque O: pasa a
  la pregunta de RF-15.37.)*
- **Test de NFR-04 (`tests/test_nfr04_prompts.py`):** proveedor simulado que guarda cada petición; recorre todos los
  agentes del `registry` con una usuaria sembrada y falla si aparece su nombre, correo, teléfono, dirección o un dato
  delicado. RT-21 en `specs/system.md`.

## Rama `privacidad-seguridad` (S; RF-15.23 a 15.28)
- **Puntos de control:** migración `s15_seguridad`: RLS en `checkpoints`, `checkpoint_blobs` y `checkpoint_writes`,
  con política `thread_id IN (select 'candidatura-' || id from candidaturas)` (la RLS de `candidaturas` ya limita a la
  usuaria). `web/checkpointer.py`: una conexión por tarea con `app.usuaria_id` puesto, en vez de una fija por proceso.
- **`llm_llamadas`:** `REVOKE SELECT` a `horma_app`; funciones `SECURITY DEFINER` para los agregados de
  `web/repositories/costes.py` y `web/alertas.py`, que devuelven solo cifras.
- **Cookie:** `web/routers/auth.py` deja de guardar `sub`; `web/auth/sesion.py` (`es_admin`) lee `google_sub` de su
  fila. `/api/yo` deja de devolver `sub`.
- **Plazos:** periódica `plazos` en el `worker` (una vez al día, con el cerrojo de la 018): `llm_llamadas` > 12
  meses; `tareas` e `importaciones` terminadas > 90 días. Caddy: registro de accesos a archivo con `roll_keep_for
  720h`; la API con `--no-access-log` en `docker-compose.prod.yml` (cruce con `despliegue-servidor`, carril B).
- **Exportar y `--traza`:** `web/routers/recomendaciones.py` exige administradora y caso propio; el JSON lleva
  `"_marca": "HORMA-DATOS-REALES"`. `cli.py` escribe `--traza` solo bajo `.local/` (en `.gitignore`).
  `tests/test_sin_datos_reales.py` recorre `git ls-files` y falla si encuentra la marca.
- **`docs/revision-lineas-rojas.md`:** tabla de proveedores (Anthropic, Google, Apify, OVH, Sentry, servicio de
  aviso).

## Rama `privacidad-cuenta` (B, C, D; RF-15.8 a 15.22)
- **Registro (`web/privacidad/registro.py`, nuevo):** lista de tablas con dueña y su vía (`usuaria_id`, o colgada de
  otra, como `checkpoints` por el hilo). `tests/test_registro_duenas.py` lee `information_schema` y `pg_class`
  (RT-22): toda tabla con `usuaria_id` o con clave hacia una con dueña está en el registro y tiene RLS.
- **Migración `s15_cuenta`:** `usuarias` gana `ultima_entrada`, `baja_pedida_en`, `aviso_inactividad_en`,
  `politica_version` y `politica_vista_en`; tabla `consentimientos` (usuaria, tipo, versión, dado_en, retirado_en)
  con RLS; tabla `cuentas_borradas` (número interno y fecha; sin RLS, solo inserción). `DELETE` para `horma_app` en
  las tablas con dueña que no lo tengan.
- **Servicio (`web/services/cuenta.py`, nuevo):** `descargar` (ZIP en memoria: `datos.json`, `cv/`, `LEEME.txt`),
  `pedir_baja`, `recuperar`, `borrar` (recorre el registro de hojas a raíz dentro de una transacción con la sesión
  de la usuaria; luego sus archivos y su fila; luego la línea en `cuentas_borradas`). Rutas en
  `web/routers/cuenta.py` (`GET /api/cuenta/descarga`, `POST /api/cuenta/baja`, `POST /api/cuenta/recuperar`).
- **Cuenta cerrada:** el login con `baja_pedida_en` lleva a `/recuperar`; `presupuesto.encolar` y los recorridos por
  usuarias de las periódicas (notas de ofertas nuevas, alertas) saltan las cuentas cerradas.
- **Periódicas:** `bajas` (borra las de más de 30 días) e `inactividad` (avisa a los 12 meses por el canal de correo
  del paso 7; hasta que exista, solo lo anota; borra al mes del aviso). Con el cerrojo de la 018.
- **Borrar un CV (RF-15.13):** `web/services/cv.py` (`eliminar`) borra además las citas de `origen` que lo señalan y
  las versiones anteriores del perfil hechas con él (`web/repositories/perfiles.py`).
- **Borrar una candidatura (RF-15.14):** `DELETE /api/candidaturas/{id}`, que borra eventos, versiones del CV y el
  hilo (`checkpointer.borrar_hilo`); botón en `static/candidatura.js`.
- **Configuración:** `static/configuracion.html` y `.js` (consentimientos, tus datos, enlaces); en la cabecera
  (`static/comun.js`) su nombre abre Configuración.
- **Textos legales:** `static/privacidad.html`, `static/proveedores.html` y `static/aviso-legal.html`; los datos de
  la responsable llegan de `GET /api/legal` (ajustes del servidor). Textos de F9, apartado 11, con los cambios de la
  spec (nombre y correo de Google, 16 años, 30 + 14 días, OVH). Bajo el botón de Google (`static/index.html`) y en
  «Sube tu CV», los avisos de RF-15.19 y 15.20. Versión de la política en `config.py`; al entrar con una versión
  vieja, la ve antes de seguir.

## Bloque N · Correo con tus ofertas nuevas (RF-15.29 a 15.35; D-324, paso 7)
Tras el resto del paso 7, en el carril B (D-362): usa su correo saliente (SES, D-180) y sus tareas periódicas.

- **Datos (una migración pequeña):** en los ajustes de la usuaria, `correo_ofertas` (`nunca`, `semanal` o `diario`;
  `nunca` de fábrica) y `correo_ofertas_ultimo` (fecha del último enviado). El consentimiento, con el de siempre.
- **Periódica `correo_ofertas`** (en el `worker`, con cerrojo y clave por usuaria y periodo, como las del paso 11):
  busca con `buscar_ofertas` y la copia de «Qué buscas», puntúa lo que falte con el tope de lo que Horma hace sola
  (spec 017) y monta el correo con una plantilla fija (HTML y texto), con los textos escapados.
- **Baja:** enlace con un token firmado (sin sesión) y la cabecera `List-Unsubscribe` con `List-Unsubscribe-Post`;
  las dos retiran el consentimiento. Rebotes y quejas, por el aviso de SES a un aviso web, como el correo entrante del paso 7 (D-256).
- **Cuenta:** el apartado, con el interruptor y la frecuencia; sin correo de contacto, el aviso con el enlace.
- **Guardia (matiza RT-20, RF-15.34):** regla propia en `canales/guardia.py`, como la del cobro (019, S20): este correo
  sale aunque `HORMA_ENVIO_MODO` siga en `prueba`, solo a su correo de contacto y con `correo_ofertas` vigente.
  `system.md` (RT-20 matizado), al cerrar.
- **Política:** versión nueva con la finalidad, el proveedor (SES) y la baja.
- **Coste:** 0 USD de construir (correo y modelo simulados). En uso, SES ~0,10 USD por 1.000 correos y la puntuación
  dentro de los 0,10 USD al día de lo que Horma hace sola: no sube ningún tope.

## Costes
| Qué | Cuánto |
|---|---|
| Infraestructura y proveedores | 0 € al mes: nada nuevo; Google `profile` es gratis |
| Eval `perfil` con marcadores (T07), una pasada con `--tope-coste 2` | ≤ 2 USD |
| Pruebas de Mar en el servidor (subir CV y rehacer perfil con la cuenta de prueba) | ≤ 0,5 USD |
| **Sobre del paso** | **2,5 USD**; el agente para si va a pasarlo |

## Orden
1. `entrada-cerrada`, en cuanto se firme: antes de desplegar (018, semana 2).
2. `privacidad-modelo` y `privacidad-seguridad`, en paralelo si hay dos carriles libres; si no, en este orden.
3. `privacidad-cuenta`, la última: usa el registro y cierra con el lote de pruebas de Mar en el servidor.

## Rama `cv-original` (bloque O; RF-15.6 y RF-15.36 a 15.42; D-336, D-353) — carril A, ~2,5 días, 0 USD
Rutas relativas a `horma/web/`.

- **Datos (una migración):** `cv_archivos` gana `huella text` y `clave_envuelta bytea`. `ruta` sigue sin nulos
  (RF-18.13): sin original lleva un nombre que no se escribe en disco; `tiene_original` es «hay `clave_envuelta`». Sin
  tabla nueva: el registro de tablas con dueña no cambia.
- **Cifrado (`cifrado.py`):** `cifrar_archivo(bytes)` → (cifrado, clave envuelta) y `descifrar_archivo`. Clave Fernet
  nueva por archivo, envuelta con `HORMA_CLAVE_DATOS`.
- **Subida (`services/cv.py`, `routers/cv.py`):** `/api/cv` y `/api/cv/lote` ya no escriben el archivo; huella siempre
  (sustituye a `rutas_de_igual_tamano` y a leer los archivos para comparar). La respuesta lleva, por documento, `id` y
  `lineas_quitadas` (también las de `cubrir_bajas`, que pasa a devolver las líneas que cambia), que no se guardan ni van
  al registro; por repetido, el `id` del que ya está y su `tiene_original`.
- **Guardar (`PUT /api/cv/{id}/original`, nueva):** recibe el archivo otra vez, comprueba dueña, tamaño y que la huella
  coincide (si no, 409), lo cifra, lo escribe y da el consentimiento con `cuenta.dar_consentimiento`, todo o nada.
- **Lectura:** `servicio.archivo` devuelve bytes descifrados en memoria; `/archivo`, `/ver`, `/paginas` y
  `paginas_pdf` pasan de ruta a bytes, con `Cache-Control: private, no-store`. Nunca se escribe en claro en disco.
  `/api/cv` da `tiene_original`.
- **Borrado:** `DELETE /api/cv/{id}/original`; retirar `cv_original` (`cuenta.retirar_consentimiento`) borra todos.
- **Descarga (`services/cuenta.py`):** descifra los que haya; `clave_envuelta` y `ruta`, internas.
- **Pantallas:** la pregunta, una ventana con el componente de la guía, tras «Sube tu CV» y «Subir archivos», con la
  alerta si hay líneas; la página conserva los archivos en memoria hasta la respuesta. Fuera el bloque plegado «Líneas
  que no hemos enviado». «Ver», «Descargar» y «Borrar el original» según `tiene_original` (`static/perfil.js`, `textos.js`); aviso de RF-15.20; política (`legal.py`: en la versión única
  del paso 7 si aún no ha salido, D-311; si no, versión nueva) y `LEEME.txt`. `cv_original`, con su versión y el texto
  de la pregunta en `legal.py`, y su nombre en «Tus consentimientos» (`configuracion.js`): «Guardar el archivo original
  de tus documentos».
- **Originales de antes:** comando `python -m horma.web.services.purgar_originales` (anota la huella, borra el archivo y vacía `lineas_quitadas`; se puede
  repetir), 🛑 con el OK de Mar (T36), donde estén: su Horma local o, si el bloque llega tras la mudanza (018, T18),
  producción. Hasta entonces cuentan como sin original (sin `clave_envuelta`): no se sirven.
- **Copias y clave (018):** `copia.sh` no lleva `.env.produccion` (hoy tampoco); un test lo fija. `HORMA_CLAVE_DATOS`
  entra en `.env.produccion.example` en la 018 (T15, D-344): sin ella, producción no guardaría ningún original.

Descartado: cifrar los originales de hoy (sin consentimiento); borrado a los 30 días (opción 2 de F25-D1);
descifrar a un archivo temporal; preguntar solo si se detecta algo (el filtro no es infalible) y guardar el archivo en el
servidor mientras contesta (D-353).

## Rama `filtro-ampliado` (bloque P; RF-15.43 a 15.50) — tras la 020, ≤ 0,6 USD
Rutas relativas a `horma/`. Sin migración, tabla, agente, pantalla ni dependencia nuevos: módulos que ya existen, una ventana y textos.

- **Lo del oficio, en un solo sitio (`tools/datos_delicados.py`):** `sin_lo_del_oficio(plano)` borra del texto, antes de buscar, lo que
  habla de otras personas o del trabajo; los patrones se aplican a lo que queda. La usan las dos barreras. Aparta:
  - un grupo de personas y hasta ocho palabras detrás («personas», «pacientes», «alumnado», «niños», «familias», «población»…),
    parando en la puntuación y en la primera persona («…y tengo», «soy», «mi»), para que «Atiendo a personas mayores y tengo
    discapacidad» se vea;
  - expresiones fijas: «imagen para el diagnóstico», «diagnóstico de/por…» (sin dos puntos ni «mi»), «profesora de religión», centro +
    «católico/religioso», «edad media», «tercera edad», «edades», «preparación al nacimiento», «empresa … nacida», «casa viuda de».
- **Filtro ampliado (mismo archivo):** tres niveles.
  1. *En cualquier línea,* frases en primera persona, etiquetas y cargos. Salud: «tengo», «padezco», «me diagnosticaron», «mi diagnóstico es», «superé»… + una
     condición de una lista (TDAH, TEA, epilepsia, diabetes, cáncer, esclerosis, fibromialgia, VIH, ansiedad, depresión…), «en
     tratamiento oncológico/médico/psicológico», «discapacidad» con un %. Partidos y sindicatos, solo tras un cargo o una
     adhesión: «podemos», «uso» y «sumar» son palabras corrientes.
  2. *Un tramo entero entre separadores* («·», «|», «;», coma, paréntesis, guion o varios espacios): adjetivos de salud y de
     religión, «de etnia gitana», y lo que empieza por «nacida en», «natural de», «de origen» o «en tratamiento».
  3. *Solo en la cabecera:* gentilicio, edad y fecha sueltos. Va en `limpiar`, que ve el documento entero; `filtrar` (textos
     sueltos) no tiene cabecera. «Español» no cuenta si en la línea hay otro idioma o un nivel.
- **Segunda barrera (`tools/rasgos_personales.py`):** `rasgos_personales(texto, de_ella=False)`. Con `de_ella=True` pasa antes por
  `sin_lo_del_oficio`: en `flows/perfilar.py`, `web/services/perfil.py` y las comprobaciones del CV y la carta
  (`web/services/candidaturas.py`, `flows/candidatura.py`). Ofertas, explicaciones del `matcher`, guía de estilo y evals siguen
  igual: «buscamos personas jóvenes» se tiene que ver. La edición del perfil mira también `tiene_dato_delicado(…, contado=True)`.
- **«Ideas para medir logros» (`web/services/ideas_logros.py`):** `filtrar` sobre cargo y descripción; si el cargo se queda vacío,
  solo las preguntas generales, sin llamar al modelo.
- **Nombre de pila (`llm/marcadores.py`):** cuatro patrones más en `_patrones_del_nombre`, con el nombre en un grupo, y la
  comprobación de la mayúscula sobre el texto original. Se repone como los demás marcadores.
- **Eval (`evals.py`):** la entrada de `perfil` pasa por `limpiar`; un caso nuevo, el 21, con «Voluntaria en la Parroquia San Juan…».
- **Texto neutro (RF-15.47; `tools/datos_delicados.py`):** `neutralizar(texto) -> (texto, cambiadas)`, por líneas y con el texto entero a la
  vista (apartado y línea de al lado). `limpiar` y `filtrar` la llaman lo primero. Dos listas: nombres que revelan por sí solos («parroquia»,
  «Cáritas», «mezquita», «CCOO», «Orgullo»…) y sustantivos de entidad («asociación», «colectivo», «campaña»…) que solo cuentan con una palabra
  que revela detrás. El nombre acaba en la puntuación, una fecha o un gerundio, y se lleva sus siglas entre paréntesis.
  - *Dónde se enseña:* la subida y la entrevista devuelven `nombres_cambiados` junto a `lineas_quitadas`; tampoco se guardan.
  - *A mano:* `services/perfil.py` (todos los campos; una actividad ya no pasa a «periodo cubierto» por el nombre de la entidad),
    `services/entrevista.py` y `editar` de `services/candidaturas.py`. `_limpiar_datos` (`flows/perfilar.py`) la llama antes de descartar nada.
  - *Dos voluntariados distintos se llaman igual:* en `flows/perfilar.py`, `_clave` añade las fechas cuando la entidad es la neutra, y
    `_contradicciones` no los compara. Sin esto, al rehacer el perfil se perdería uno o se preguntaría por fechas que no chocan.
- **Nombre con permiso (RF-15.48 y 15.50; `services/contacto.py`):** en `usuarias.contacto`, junto al nombre de ella, la clave
  `entidades`: `{"1": "<cifrado>"}`, con `web/cifrado.py`. No entra en el esquema `Contacto`, así que su API no la devuelve;
  `repositories/contacto.py` guarda con `contacto || :c` para no pisarla. Un número borrado queda a `null` y no se reutiliza: una candidatura
  antigua nunca enseñará otra entidad.
  - *Enlace:* al poner el nombre, ese dato pasa a decir «una entidad social (1)» en una versión nueva del perfil. Sin número, nunca se sustituye.
    `copia_ciega` quita el número: no cambian las huellas, y ni se recalculan notas ni se vuelve a clasificar (0 USD).
  - *Rutas:* `PUT` y `DELETE /api/perfil/{campo}/{indice}/entidad`. `PUT` guarda nombre, versión y consentimiento, todo o nada; sin clave maestra, 503.
  - *Retirar:* `cuenta.retirar_consentimiento`, rama `nombre_entidad`: pone los nombres a `null` y borra las copias cifradas de PDF. Al cambiar el
    perfil se borran los nombres cuyo número ya no está en él.
- **Al componer (RF-15.49; `services/pdf.py`):** `con_nombres(s, texto)` cambia «una entidad social (N)» por su nombre, o le quita el número si no lo
  hay. La llaman los sitios que hoy usan `para_pdf`, para `generar_pdf` y para `leer_pdf` a la vez. Las respuestas de un formulario y la
  sugerida quitan el número.
  - *PDF aprobado:* con un nombre dentro no se guarda (`_entregar`); ya se compone al descargarlo cuando falta (RF-10.19e).
  - *Copia de lo enviado (`envios.cv_pdf` y `carta_pdf`):* cifrada con la clave maestra si lleva un nombre; un PDF empieza por `%PDF` y lo cifrado
    no, así que no hace falta otra columna. Se descifra en `para_enviar`, `fichero` y la descarga. Al retirar se borra; si aún no había salido, `_listo` ya la vuelve a preparar.
  - *Puerta única:* `para_el_modelo` añade los nombres guardados y `marcadores.Tapador` los tapa como `[ENTIDAD_1]`: red por si uno vuelve a
    entrar en un texto que las listas no ven. Si ella escribe a mano un nombre que ya puso, entra con su número.
- **«Volver a leer» (`queue/worker.py`, `_Releer`):** hoy manda al modelo el CV y la carta que ella ha editado sin pasar por el filtro. Pasan por `filtrar`
  en memoria; su texto no cambia.
- **Pantallas:** `static/perfil.js` (el dato y la ventana, con el componente de la guía), el segundo aviso de la subida, `entrevista.js` y la nota en
  la candidatura; `nombre_entidad` en «Tus consentimientos», «El nombre de la entidad de tus voluntariados», y en `legal.py` con su versión.
- **Espera:** cambiar el texto, 0,04 s en 28.000 caracteres; poner o quitar el nombre, menos de 1 s (se comprueba en T49).
- **Textos (RF-15.46):** `static/perfil.html`, `textos.js`, `index.html`, `privacidad.html` y `proveedores.html`, o donde los haya dejado la
  020; `legal.py`, en la versión única del paso 7 (D-311). `docs/revision-lineas-rojas.md`, fila de Anthropic: «los datos
  delicados que el filtro detecta» (cambia la redacción, no lo firmado).

**Cruces:** `textos.js` y las pantallas de Perfil los tocan `perfil-vistas` y `cuenta` (020) y T61 de la 014: esta rama, detrás.
Descartado en voluntariados: guardar el nombre al subir el CV (haría falta otra pregunta y guardarlo antes de que ella elija); una tabla o una
columna nuevas (migración, y el contacto ya es donde vive lo que la IA no ve); guardarlo dentro del perfil (cada versión llevaría una copia que borrar).
Descartado: un modelo que detecte nombres o datos delicados (habría que mandárselos, o alojarlo); quitar solo el trozo
de la línea (deja medias frases en el CV); una pantalla para revisar las líneas una a una (descartada el 7-dic, pregunta 2).

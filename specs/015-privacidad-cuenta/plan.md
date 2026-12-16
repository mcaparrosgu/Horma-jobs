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

---
type: tasks
title: privacidad y cuenta — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 015 (paso 4 del PRD), en cuatro ramas — entrada cerrada, lo que llega al modelo, seguridad y plazos, y cuenta —, cada tarea con su test, un sobre de 2,5 USD de modelo y un solo lote de pruebas de Mar en el servidor.
tags: [tareas, rgpd, privacidad, cuenta, configuracion]
status: active
sources: [./plan.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# privacidad y cuenta — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Cuándo:** `entrada-cerrada`, en cuanto se firme y antes de desplegar (018, semana 2). Lo demás, en el carril que
  asigne la coordinadora tras el paso 3; cada rama en su worktree, con su `.env`, su base y su puerto.
- **Cruces:** `privacidad-seguridad` toca `docker-compose.prod.yml` y el `Caddyfile`, como `despliegue-servidor`
  (018): la segunda en fusionar se rebasa. Las migraciones se numeran al fusionar, tras la última de `main`.
- **Ramas:** cuatro, un PR cada una. Cada rama se construye entera, sin parar, salvo en las 🛑.
- **Gasto:** sobre del paso, 2,5 USD (D-262): eval `perfil` en T07 (≤ 2 USD) y pruebas de Mar en T22 (≤ 0,5 USD). El
  resto, con el proveedor simulado.
- **Tests:** `$env:UV_NO_SYNC=1; uv run pytest`. Reloj falso donde haya plazos.
- **Pruebas manuales (D-262):** un solo lote, en T22, en el servidor y con una cuenta de prueba. Las otras ramas
  cierran con la suite en verde y su PR.

### Spec
- [x] T01 — 🛑 Aclaraciones, spec, plan y tareas (firmadas por Mar el 7-dic, por su resumen de una página).

### `entrada-cerrada` (RF-15.1) — 0 USD
- [x] T02 — Entrada cerrada de fábrica, lista de pruebas por correo verificado y datos de la responsable en ajustes.
  - **Test:** con la entrada cerrada, una cuenta que no es administradora ni de prueba ve «Horma aún no está abierta»
    y no se crea en `usuarias`; una administradora y una de prueba entran; con `HORMA_ENTRADA=abierta` y sin datos de
    la responsable, sigue cerrada; con ellos, entra cualquiera.
  - **Hecho (7-dic; `tests/test_s15_entrada.py`):** `horma/web/auth/entrada.py`; la cuenta ajena recibe un 403 con
    `static/cerrada.html` (comprobada a 1280 y 390 px, en claro y oscuro). Los tests de la suite abren la entrada en
    `tests/conftest.py`.

### `privacidad-modelo` (RF-15.2 a 15.7)
- [x] T03 — El nombre sale del perfil y pasa al contacto (migración `s15_nombre`); «Tu CV completo», los PDF y la
  carta lo toman de ahí.
  - **Test:** tras migrar, ningún `perfiles.datos` tiene `nombre` y el contacto lo tiene; el PDF del CV y la carta
    llevan el nombre del contacto; el esquema que ve `extractor_perfil` ya no pide nombre.
  - **Hecho (8-dic; `tests/test_s15_t03_nombre.py`):** migración `0051_s15_nombre` (provisional: se numera al
    fusionar); `Contacto.nombre`; `Perfil` sin `nombre` (descarta el heredado al validar, supuesto D-262); el CV
    maestro guardado va sin encabezado de nombre y `GET /api/perfil` lo antepone para «Tu CV completo»; el nombre
    se edita junto al contacto en Perfil. `copia_ciega` ya no borra el nombre: lo tapa la puerta única (T06).
- [x] T04 — Nombre al subir: alcance `profile` en Google, prellenado y campo obligatorio antes del primer CV; aviso
  de RF-15.20 en «Sube tu CV».
  - **Test:** con Google simulado que da `name`, el campo sale prellenado; sin nombre, `POST /api/cv` responde 422 con
    el texto; con nombre, se guarda en el contacto; a 390 px, el campo y el aviso caben.
  - **Hecho (8-dic; `tests/test_s15_t04_nombre_al_subir.py`):** `exigir_nombre` en `web/services/cv.py` (`/api/cv` y
    `/api/cv/lote`, campo `tu_nombre`); Google con `openid email profile`; el nombre de Google prellena el contacto
    si está vacío (supuesto, D-262: se guarda al entrar, como el correo). **Sin comprobar a 390 y 1280 px:** el
    carril no puede reconstruir Docker (`--build`) por falta de memoria; se hace con `capturas.js` al cerrar la rama.
- [x] T05 — Datos delicados (`tools/datos_delicados.py`) en la subida y en los textos libres; `lineas_quitadas` y su
  bloque plegado en Perfil. *(D-353: el bloque O deja de guardarlas y las enseña al subir.)*
  - **Test:** un CV de prueba con una línea de cada categoría (salud, discapacidad, religión, sindicato, orientación,
    estado civil, hijos, fecha de nacimiento, nacionalidad, DNI, NIE, pasaporte) las pierde todas y Perfil las
    enseña; en los CV de `evals/perfil` no se quita ninguna línea útil (las que quite se listan para revisarlas);
    «5 años de experiencia» y «Cruz Roja» no se quitan.
  - **Hecho (8-dic; `tests/test_s15_t05_datos_delicados.py`):** `tools/datos_delicados.py` (`filtrar`); se aplica al
    texto de `/api/cv` y `/api/cv/lote` y a `comentario` e `informacion` de la corrección de una oferta (las
    ediciones del perfil ya pasan por `rasgos_personales`); `cv_archivos.lineas_quitadas` en la migración 0051;
    bloque plegado «Líneas que no hemos enviado» en la tarjeta del CV. En `evals/perfil` quita 4 líneas, todas
    delicadas (fecha de nacimiento y nacionalidad del 01, estado civil del 02, salud del 06). El archivo original
    sigue intacto en el volumen que solo monta la API. Pantalla sin comprobar en navegador (ver T04).
- [x] T06 — Marcadores (`llm/marcadores.py`) en la puerta única, con la variable de contexto que pone el `worker`.
  - **Test:** con su nombre «Lucía Fernández Gómez», tapa «LUCIA FERNANDEZ», «Fernández» y «lucía fernández gómez» y
    no «Lucía» suelta en otra frase; tapa correos, teléfonos (+34, 6xx, fijos), enlaces y «C/ Mayor 12, 3.º B», y no
    «Madrid»; la salida repuesta valida y sus citas casan con el CV; sin usuaria en contexto (ingesta), solo tapa los
    patrones; RT-03 y RF-4.5 siguen en verde.
  - **Hecho (8-dic; `tests/test_s15_t06_marcadores.py`):** `llm/marcadores.py` (`tapar`, `reponer`, `Tapador`) y
    `llm/contexto.py` (variable de contexto); `completar()` tapa la entrada y repone la salida antes de validar; el
    `worker` pone el nombre de la usuaria al ejecutar cada tarea y `ideas_logros` también (única llamada síncrona
    de la API). Supuestos (D-262): un nombre de una sola palabra se tapa entero; las partículas («de», «del», «san»…)
    y las palabras de menos de 3 letras no cuentan como nombre; sin nada que tapar la petición queda idéntica.
    Las llamadas por lotes de ofertas (`llm/lotes.py`) no pasan por aquí: no llevan datos de ninguna usuaria.
- [x] T07 — Test de NFR-04 sobre todos los agentes (RT-21 en `specs/system.md`) y 🛑 eval `perfil` con marcadores
  (≤ 2 USD, `--tope-coste 2`). Cierre: suite en verde, `specs/index.md` al día y PR.
  - **Test:** con el proveedor simulado que guarda cada petición, ningún agente recibe el nombre, el correo, el
    teléfono, la dirección ni un dato delicado de la usuaria sembrada; el eval `perfil` no baja de su umbral (si baja,
    para y se lo trae a Mar con los casos).
  - **A medias (8-dic):** hecho el test (`tests/test_nfr04_prompts.py`: los 15 agentes del registro y de punta a punta
    subida → worker; pasa) y el eval `perfil` pone el nombre del caso en el contexto (`evals.py`; simulado: 19 de 19).
    **Falta el 🛑:** `horma eval correr perfil --flujo langgraph --tope-coste 2` (≤ 2 USD), con el OK de Mar y
    memoria libre. T07 sigue sin marcar hasta entonces; después, suite en verde, `specs/index.md` al día y PR.
  - **Eval hecho (8-dic, OK de Mar 12:04):** `perfil` con `--flujo langgraph`: 19 de 19 casos, aprobado, 0,3993 USD (de 2,5 del sobre). `fechas` 0,95; el resto al 100 %. Resultado: `evals/resultados/2026-12-08T130723-perfil.json`. Cerrada el 8-dic: tests de la 015 y de los evals en verde en local (158); la suite entera, en la CI del PR.

### `privacidad-seguridad` (RF-15.23 a 15.28) — 0 USD
- [x] T08 — RLS en los puntos de control (migración `s15_seguridad`) y conexión del checkpointer por tarea con la
  usuaria puesta.
  - **Test:** con la sesión de una usuaria, no se lee ni se escribe el hilo de una candidatura de otra; el flujo
    `candidatura` con LangGraph se pausa y se reanuda igual; el `worker` no deja conexiones abiertas tras la tarea.
- [x] T09 — `llm_llamadas` solo de inserción para la app; agregados por funciones de la base.
  - **Test:** `horma_app` no puede hacer `select` en `llm_llamadas`; `/costes` y las alertas dan las mismas cifras que
    antes con los mismos datos; las funciones no devuelven ids.
  - **Hecho (8-dic):** migración `0054_s15_seguridad` (RLS en los tres puntos de control; `llm_llamadas` sin `select` para la app y agregados por funciones; `borrar_vencidos` es `VOLATILE` porque escribe). Tests: `tests/test_s15_seguridad.py`, con Postgres en local.
- [x] T10 — Cookie sin `sub`; administradora comprobada en la base.
  - **Test:** la cookie decodificada no lleva `sub`; `/api/yo` no lo devuelve; quitar a alguien de `HORMA_ADMINS` le
    cierra el panel en la siguiente petición.
- [x] T11 — Periódica `plazos`; registro de accesos de Caddy a 30 días; la API sin registro de accesos en producción.
  - **Test:** con reloj falso, borra llamadas de 13 meses y no las de 11; tareas e importaciones terminadas de 91 días
    sí, de 89 no, y nunca las pendientes; el Compose de producción lleva `--no-access-log` y el `Caddyfile`,
    `roll_keep_for 720h`.
  - **Hecho (8-dic):** cookie `horma_sesion` sin `sub` y administradora comprobada en la base; periódica `plazos`; Compose y Caddy. Tests en `tests/test_s15_seguridad.py`.
- [x] T12 — «Exportar» y `--traza` solo para administradoras, con sus datos, en `.local/` y con la marca; test de la CI
  contra la marca.
  - **Test:** una usuaria no administradora recibe 403 al exportar; una administradora no puede exportar el caso de
    otra; el archivo lleva la marca; un archivo con la marca en `git ls-files` hace fallar el test.
  - **Hecho (8-dic):** `--traza` exige una carpeta dentro de `.local/`; `exportar` y la traza llevan la marca (`horma/marca.py`). Tests ajustados donde leían `llm_llamadas` con la app o usaban otra carpeta de traza.
- [x] T13 — Proveedores en `docs/revision-lineas-rojas.md`. Cierre: suite en verde, `specs/index.md` al día y PR.
  - **Estado (8-dic):** T12 (`tests/test_sin_datos_reales.py` y `tests/test_s15_seguridad.py`) y la tabla de proveedores de T13 escritas; tests en verde en local (solo los archivos tocados; la suite entera, en la CI); firmada por Mar el 8-dic (alcance: lo que recibe cada proveedor; «Por leer» antes del paso 9, D-171).

### `privacidad-cuenta` (RF-15.8 a 15.22) — 0 USD
- [x] T14 — Registro de tablas con dueña, test RT-22 (en `specs/system.md`) y migración `s15_cuenta`.
  - **Test:** el registro cubre las 16 tablas de hoy y `checkpoints`; una tabla de prueba con `usuaria_id` sin
    registrar, o sin RLS, hace fallar el test.
  - **Hecho (8-dic):** `web/privacidad/registro.py` (18 tablas con dueña y los 3 puntos de control, hojas primero) y `tests/test_registro_duenas.py`; migración `0055_s15_cuenta` (columnas de `usuarias`, `consentimientos`, `cuentas_borradas` y `DELETE` para la app); una sola migración para toda la rama.
- [x] T15 — «Descargar mis datos».
  - **Test:** con dos usuarias sembradas, el ZIP de una tiene una entrada por tabla del registro con sus filas, sus CV
    originales y el `LEEME.txt`, y ni una fila ni un archivo de la otra; no lleva claves ni rutas internas.
  - **Hecho (8-dic):** `GET /api/cuenta/descarga` (`web/services/cuenta.py`, `web/routers/cuenta.py`): `datos/<tabla>.json` por cada tabla del registro, `cv/`, los PDF en `candidaturas/<n>/`, `cuenta.json` y `LEEME.txt`; sin `ruta` ni `clave_id` ni el identificador de Google. Test: `tests/test_s15_cuenta_descarga.py`. El botón va en Configuración (T20).
    **Cambio (15-dic, D-368):** `cuenta.json` lleva ahora el contacto y el identificador de Google (F27 H2, T38).
- [x] T16 — Pedir la baja, recuperar y borrar del todo; periódica `bajas`.
  - **Test:** al pedirla, la sesión se cierra, sus tareas pendientes se cancelan y no se encolan nuevas; al entrar a los
    10 días ve la fecha y «Recuperar» deja todo igual; a los 31 días (reloj falso) no queda ninguna fila suya en
    ninguna tabla del registro, ni sus archivos, ni su fila, y sí la línea de `cuentas_borradas`; los datos de otra
    usuaria siguen intactos.
  - **Hecho (8-dic):** `POST /api/cuenta/baja` (pide escribir «borrar»; cierra la sesión y cancela lo pendiente), `GET /api/cuenta/baja`, `POST /api/cuenta/recuperar` y la pantalla `/recuperar`; con la baja, la API da 403 y las páginas llevan a `/recuperar`; `presupuesto.encolar` no encola (`CuentaCerrada`). `cuenta.borrar` recorre el registro; la periódica `comprobar_bajas` (diaria, con cerrojo). Funciones de la base en la migración 0055. Tests: `tests/test_s15_cuenta_baja.py`. El botón «Borrar mi cuenta» va en Configuración (T20); las notas de ofertas nuevas y las alertas ya no la alcanzan porque dependen de `encolar`.
- [x] T17 — Borrar un CV borra lo derivado.
  - **Test:** tras eliminar un CV, no hay citas de `origen` que lo señalen ni versiones anteriores del perfil hechas
    con él; lo que ella escribió (origen «usuaria») sigue; las candidaturas no cambian.
  - **Hecho (8-dic):** `perfiles.purgar_de_cvs_borrados` (versiones con `cv_id` de un CV ya borrado y sus citas): al guardar una versión rehecha sin huérfanos purga las anteriores; sin ningún CV, purga todas. Tests: `tests/test_s15_borrar_cv_derivados.py`; `test_s8_t42` ajustado (la versión del último CV ya no se conserva).
- [x] T18 — «Borrar esta candidatura».
  - **Test:** borra la candidatura, sus eventos, sus versiones del CV y su hilo; otra suya no cambia; sin sesión o con
    la de otra, 404.
  - **Hecho (8-dic):** `DELETE /api/candidaturas/{id}` (borra sus eventos por cascada, sus tareas y el hilo); botón «Borrar esta candidatura» con confirmación al pie de la candidatura. Tests: `tests/test_s15_borrar_candidatura.py`.
- [x] T19 — Periódica `inactividad`.
  - **Test:** con reloj falso, a los 12 meses sin entrar anota el aviso (o lo envía si ya hay canal de correo); si entra,
    se anula; al mes del aviso se borra como en T16; sin correo, se borra a los 13 meses.
  - **Hecho (8-dic):** periódica `inactividad` (diaria, con cerrojo) que anota `aviso_inactividad_en` a los 12 meses; entrar lo anula; `bajas` borra al mes. **Supuesto:** no hay canal de correo, así que no se envía nada y la cuenta se borra a los 13 meses (RF-15.16, «sin correo»). Tests: `tests/test_s15_cuenta_baja.py`.
- [x] T20 — Configuración: nombre en la cabecera, consentimientos y tus datos.
  - **Test:** el nombre abre Configuración en todas las pantallas; con un consentimiento de prueba, «Retirar» lo deja
    con fecha de retirada y la función que lo usa lo ve retirado al momento; sin ninguno, sale el texto de RF-15.18; a
    390 px, todo cabe.
  - **Hecho (8-dic):** `/configuracion` (consentimientos con «Retirar», «Descargar mis datos», «Borrar mi cuenta» con la palabra «borrar», enlaces a `/privacidad`, `/proveedores` y `/aviso-legal`, que crea T21); `GET /api/cuenta/consentimientos` y `POST …/{id}/retirar`; la persona de la cabecera es un enlace («Tu cuenta» si no hay nombre; en móvil, solo el círculo). Tests: `tests/test_s15_configuracion.py`. **Capturas (9-dic):** sin comprobar; se repiten tras reconstruir. La de `/configuracion` a 390 px salió con Ofertas, sin validar; el navegador se cuelga por falta de memoria.
    **Cambio (15-dic, D-368):** «Descargar mis datos» lleva también su contacto y su identificador de Google (T38).
- [x] T21 — Política, proveedores, aviso legal, texto bajo Google y versión de la política.
  - **Test:** las tres páginas responden sin sesión y llevan los datos de la responsable de los ajustes; con una versión
    nueva, la usuaria la ve al entrar antes de seguir y queda registrada; el texto bajo el botón de Google es el de
    RF-15.19.
  - **Hecho (8-dic):** `/privacidad`, `/proveedores`, `/aviso-legal` (sin sesión; datos de la responsable de `GET /api/legal`, de los ajustes), texto de RF-15.19 bajo Google, versión en `web/legal.py`; `/api/yo` da `politica_pendiente` y `/politica-nueva` la muestra antes de seguir; `POST /api/cuenta/politica/vista` la registra. Tests: `tests/test_s15_textos_legales.py`. **Capturas (9-dic):** solo `/privacidad` a 390 px en claro, bien; el resto se repite tras reconstruir. `capturas.js` ya incluye las cinco pantallas nuevas. Textos: borradores de F9, a revisar por la asesoría (DEP-04) antes del paso 9.
- [x] T23 — **Fallo (10-dic):** el filtro de datos delicados deja pasar al modelo, en un CV, «baja por ansiedad»,
  «por depresión», «por una operación»… (RF-15.5). «Baja por enfermedad, 2019-2020» se conserva en el set `perfil`
  porque la spec 009 (RF-9.1d) guarda las fechas de una baja como periodo cubierto, sin el motivo. Falta decidir cómo
  cumplir las dos; sin tocar código.
  - **Decidido (D-322):** al subir el CV, el código cambia solo la expresión («Baja por
    enfermedad, 2019-2020» → «Periodo cubierto, 2019-2020») y apunta las fechas como periodo cubierto: el motivo no se
    guarda ni llega al modelo. Sin migración ni agente; ~medio día; eval `perfil` ~0,40 USD.
  - **Hecho (11-dic):** `cubrir_bajas` (`horma/tools/datos_delicados.py`) al subir, antes del filtro; `perfilar` apunta
    las fechas como periodo cubierto. Tests: `tests/test_s15_t23_baja_en_cv.py`. Eval `perfil` con el caso 20: 20 de
    20, 0,4141 USD. Los CV ya subidos hay que volver a subirlos.
- [x] T30 — **Fallo (11-dic, D-333):** «he estado de baja», sin motivo, pasaba al modelo. Ahora sale como en T23: en la
  entrevista se quita la línea (RF-16.15) y en el CV pasa a «Periodo cubierto». Solo código, 0 USD.
  - **Test:** `tests/test_s15_t30_baja_sin_motivo.py`. Lo ya guardado no se vuelve a filtrar: el CV se vuelve a subir y
    la respuesta de la entrevista se edita.
- [x] T37 — **Fallo (12-dic):** en un CV de varias líneas, «estuve de baja por ansiedad» se quedaba en «Periodo cubierto por
  ansiedad» y el motivo llegaba al texto guardado y al modelo: dos patrones de `cubrir_bajas` solo cerraban el motivo en la
  última línea. Tampoco veía el motivo partido en dos líneas, como lo deja un PDF. Arreglado
  (`tests/test_s15_t23_baja_en_cv.py` y `test_s15_t37_baja_varias_lineas.py`). No limpia los CV ya subidos.
- [ ] T22 — 🛑 Lote de pruebas de Mar en el servidor (≤ 0,5 USD), puerta del paso 4 y cierre: suite en verde,
  `specs/index.md` y PRD al día, y PR.

### P · `filtro-ampliado` (RF-15.43 a 15.50 y RF-15.7; F27, H1, H8 y H10; D-387) — tras la 020; ≤ 0,6 USD
T41 es del carril A (H5). Orden: T43, T48, T44, T49, T45, T46 y T47: primero lo que no se debe quitar; después, ampliar.

- [x] T42 — 🛑 Aclaraciones, spec, plan y tareas del bloque P: las firma Mar por su resumen de una página.
  - **Firmado (20-dic, 10:25):** «si.», a «Filtro de datos delicados: ¿lo firmas, con un gasto máximo de 0,6 USD?».
- [x] T50 — 🛑 Corrección por D-387 (voluntariados; RF-15.47 a 15.50, T48 y T49): la firma Mar por su resumen de una página, antes de T43.
  - **Firmado (20-dic, D-388):** «Sí, la firmo (Recomendado)», a «Voluntariados: ¿firmas la corrección de la spec, que cambia una línea roja?»; y los empleos,
    «A · Dejar el nombre (Recomendado)».
- [x] T43 — Lo del oficio no se quita, en las dos barreras (RF-15.45).
  - **Test:** se quedan, en el filtro y en el perfil (extraído y escrito a mano), «Técnico Superior en Imagen para el
    Diagnóstico», «Diagnóstico de averías en vehículos», «Profesora de Religión en primaria», «Enfermera en la Unidad de Salud
    Mental», «Integradora social con población gitana», «Practicante de Contabilidad en Banco Andino», «Colegio Madre de Dios»,
    «Universidad Católica de Valencia», «Gestión de nóminas y afiliación a la Seguridad Social», «Tramitación de NIE y DNI
    para clientes», «Startup nacida en 2015», «Atención a niños de 3 a 6 años de edad» y «Soy auxiliar de personas con discapacidad»;
    se quitan «Atiendo a personas mayores y tengo discapacidad», «Trabajo con niños. Soy celiaca», «Mi diagnóstico es TDAH» y
    todo lo que hoy ven las dos barreras en sus tests; en una oferta, «personas jóvenes» se sigue viendo.
  - **Hecho (22-dic; `tests/test_s15_t43_lo_del_oficio.py`):** `sin_lo_del_oficio` y `rasgos_personales(…, de_ella=True)`.
- [x] T44 — Filtro ampliado (RF-15.5 y RF-15.44), también en la edición del perfil, en «ideas para medir logros» y en «Volver a leer».
  - **Test:** los 12 casos de F27 (H1); «Soy ecuatoriana», «Tengo 42 años y mucha energía», «33 % de discapacidad», «Superé un
    cáncer en 2019», «Miembro del comité de empresa», «Concejala de Podemos», «Permiso de trabajo en vigor», «Nationality: Spanish»,
    «Date of birth: 12/03/1985» y «Data de naixement: 12/03/1985»; «Española», «42 años» y «12/03/1985», solo en la cabecera. Se
    quedan: «Tengo 20 años de experiencia», «Concejala de Cultura», «Administrativa en CCOO», «Formación en autismo y TDAH»,
    «Español, inglés B2», «Permiso de conducir B», «Certificado de manipulación, 12/03/2019» y la fecha de una carta. En los textos de
    `evals/`, lo único nuevo que quita es «Edad: 27 años»; un CV de 28.000 caracteres, en menos de 1 s. Con «Tengo TDAH» escrito en el CV de una
    candidatura, «Volver a leer» no lo manda al modelo y el CV guardado no cambia.
  - **Hecho (22-dic; `tests/test_s15_t44_filtro_ampliado.py` y `test_s15_t44_otras_entradas.py`):** tres niveles en
    `tools/datos_delicados.py`; la cabecera, las líneas hasta el primer apartado (15 como mucho) y «Datos personales».
- [x] T48 — Voluntariados con texto neutro (RF-15.47), en todo lo que ella sube o escribe.
  - **Test:** cambian, y conservan fechas y tareas, «Voluntaria en…»: «Cáritas», «la parroquia San Juan», «una iglesia cristiana», «la mezquita de la M-30»,
    «la asociación LGTBIQA+ de Sevilla», «LGBT», «LQTBIQA+», «el Orgullo de Madrid», «una asociación de lesbianas», «grupo de apoyo a personas trans», «la
    asociación de VIH», «la Asociación Española contra el Cáncer (AECC)» (sin dejar las siglas), «CCOO», «la campaña de un partido» y «la Asociación de
    Mujeres Ecuatorianas»; también «Fui voluntaria en mi parroquia repartiendo comida», «Cáritas Madrid» bajo «VOLUNTARIADO» y «Parroquia San Juan» en la
    línea de encima de «Voluntaria». «Catequesis para niños» desaparece de su línea.
    Se quedan: voluntaria en «Cruz Roja», «el banco de alimentos», «un hospital», «una residencia de personas mayores»; y como empleo, «Administrativa en la
    Parroquia San Juan», «Administrativa en CCOO», «Profesora en el Colegio Católico San José». «Psicóloga en una asociación LGTBI» cambia, no se pierde y admite el nombre (T49).
    Ningún texto de `evals/` cambia. El nombre no está en la base ni en los registros tras subir un CV, editar el perfil, responder la entrevista y editar
    una candidatura. Dos voluntariados en entidades distintas siguen siendo dos al subir otro CV.
  - **Hecho (22-dic; `tests/test_s15_t48_voluntariados.py`):** `neutralizar`; la subida y la entrevista devuelven
    `nombres_cambiados`. Los avisos en pantalla van en T47 y T49.
- [x] T49 — El nombre en su CV, con permiso (RF-15.48 a 15.50).
  - **Test:** sin elegir, al cerrar la ventana o sin clave maestra, no se guarda nada y el PDF dice «una entidad social»; con «Que salga el nombre», la base
    solo lo tiene cifrado, hay un consentimiento `nombre_entidad` con su texto y el nombre sale en «Tu CV completo», en el CV y en la carta, y no en
    la petición al modelo, la pantalla de la candidatura, una respuesta de formulario ni la API del contacto. Con dos voluntariados y un nombre, el otro
    sigue neutro; tras quitar un nombre y poner otro, una candidatura antigua no enseña el nuevo. Guardar el contacto no borra los nombres.
    Retirar borra nombres y copias de PDF al momento, y el PDF ya aprobado sale neutro; borrar el dato borra el suyo; `cuenta.json` los lleva legibles y
    otra usuaria no llega a ellos. Poner y quitar el nombre no encola tareas ni deja notas desfasadas.
  *Hecho (22-dic; `web/entidades.py`, sin migración ni gasto). Las pantallas, sin capturas: se miran en T47.*
- [x] T45 — Nombre de pila en saludo y firma (RF-15.43).
  - **Test:** se tapa en «Un saludo, Lucía», «Atentamente,» con «Lucía» dos líneas después, «Fdo.: Lucía», «Gracias por su tiempo, Lucía», «Soy
    Lucía», «me llamo lucía», «Lucia F. Gomez» y «Un saludo,» con «Mar» debajo; no en «Hotel Mar», «Mar Menor», «color Rosa»,
    «Colegio El Pilar», «soy clara y directa» ni «Lucía vive en Madrid»; repuesto, el texto es idéntico y las citas casan (RT-08).
  *Hecho (22-dic; `llm/marcadores.py`, `tests/test_s15_t45_nombre_de_pila.py`).*
- [x] T46 — Test de RF-15.7 completo (H10): una línea de cada categoría nueva, un voluntariado de cada tipo con su nombre guardado y el nombre en la firma, en todos los agentes, en el
  reintento y, con base, en `lotes.peticiones` con filas reales. 🛑 Eval `perfil` pasando por `limpiar`:
  `horma eval correr perfil --tope-coste 0.6`, con la firma de T42.
  - **Test:** falla al quitar un patrón nuevo cualquiera; el eval no baja de su umbral (si baja, para y se lo trae a Mar con los casos).
  *Hecho (22-dic): eval `perfil` 21/21 APROBADO, 0,4293 USD, una pasada (D-384); sector y familia 0,95 por el caso 21.*
  *El sector esperado del caso 21 (una recepcionista de clínica como «servicios_profesionales») parece mal puesto; no se cambia sin volver a medir.*
- [x] T47 — Textos (RF-15.2, 15.20, 15.46 y la política), recuento de lo guardado y cierre.
  - **Test:** los textos son los de la spec; en `static/` no queda «la IA no lo ve» sin «completo», ni «no guarda datos delicados» ni «no guarda los
    datos delicados»; capturas a 1280 y 390 px, en claro y en oscuro, de Perfil (con la ventana del nombre, abierta y con él puesto), el aviso al subir, la entrevista, la portada, la política y proveedores.
  - **Recuento, solo lectura,** donde estén los datos de Mar: cuántos documentos, respuestas y voluntariados cambiarían con el filtro nuevo; ella
    los vuelve a subir o los edita, y su perfil recupera lo que T43 le devuelva. Suite en verde, `specs/index.md` y PR.
  *Hecho (22 y 23-dic). Textos hechos (`tests/test_s15_t47_textos.py`) y capturas a 1280 y 390 px, en claro y en
  oscuro, miradas. La política va en este PR, para que diga lo que hace el código, sin versión nueva (D-311): la versión única se sube al cerrar el paso 7.*
  *Recuento, tras fusionar y desplegar, en el servidor (solo lectura, solo cuentas):*
  `docker compose exec api python -m horma.recuento_delicados <id_de_usuaria>`
  *23-dic, con la usuaria de Mar: de 3 documentos, 2 perderían líneas y 0 cambiarían un nombre de entidad; de 7 respuestas, 0 y 0; en el
  perfil, 0 voluntariados y 0 datos más. La otra cuenta, todo 0. No se ha cambiado nada.*

- [x] T53 — Fallos de la segunda revisión del bloque P (RF-15.13, 15.45, 15.47 y 15.50; cambio pequeño, sin spec nueva).
  - **Test:** `test_s15_t53_segunda_revision.py`; probado sin base (el de quitar, corregir y borrar el CV, con base, lo corre la CI).
  - **Límites escritos:** dentro de un voluntariado hay falsos positivos menores («enfermedad del olivo»). Un nombre seguido de
    «en» o «y» puede dejar fuera un trozo suyo que no revela nada («… en Acción»), o llevarse lo que venía detrás («la parroquia
    San Juan y el comedor»). «… para extranjeros» sigue contando como dato personal al editar el perfil. Miles de líneas vacías
    con una baja que cubrir tardan segundos.
    Una copia cifrada por otro nombre que además menciona el borrado fuera del perfil también cae. Un empleo en la misma frase
    que un voluntariado puede perder el nombre. Si «Catequista» va sola en una línea, «Grupo de primera comunión» en la
    siguiente no se quita (visto el 22-dic); «Monitora catequista», sin «y», quita la línea entera.

### N · `correo-ofertas` (RF-15.29 a 15.35; D-324) — tras el paso 7, carril B (D-362); 0 USD
- [x] T24 — Migración: `correo_ofertas` y `correo_ofertas_ultimo` en los ajustes de la usuaria; consentimiento
  `correo_ofertas`.
  - **Test:** `nunca` de fábrica; en el registro de tablas con dueña; «Descargar mis datos» lo incluye.
- [x] T25 — Apartado en «Cuenta» (RF-15.29).
  - **Test:** encender pide el consentimiento con su texto y marca «Cada semana»; sin correo de contacto, el aviso y el
    enlace a «Tu perfil»; apagar lo retira; capturas a 1280 y 390 px, en claro y en oscuro.
- [x] T26 — Periódica `correo_ofertas` (RF-15.30, 15.31, 15.34).
  - **Test (reloj falso, correo y modelo simulados):** el lunes a las 8:00 sale uno con las nuevas desde el anterior;
    ninguna oferta repetida; sin ofertas, ningún correo; con pase, solo nota 50 o más y hasta 10; al acabarse el tope,
    las que faltan van sin nota; en el gratuito, sin puntuar; lanzada dos veces, un solo correo; con `HORMA_ENVIO_MODO`
    en `prueba`, sale a su correo de contacto con el consentimiento vigente, y a otra dirección o sin él, no (RT-20).
- [x] T27 — Plantilla y baja (RF-15.32, 15.33).
  - **Test:** una oferta con HTML o instrucciones en el título sale escapada; sin datos del CV; el enlace de baja sin
    sesión retira el consentimiento y enseña su texto; `List-Unsubscribe-Post` hace lo mismo; un token cambiado no vale.
- [ ] T28 — Rebotes y quejas (RF-15.34) y política nueva (RF-15.35).
  - **Test:** un rebote simulado apaga el correo de esa usuaria y lo dice en «Cuenta»; la política sube de versión y la
    explica.
  - **Estado (29-dic):** rebotes hechos y en CI; el texto está en `clarifications.md` y la versión la sube el PR de las
    alertas (D-311). Se marca con ella.
- [ ] T29 — 🛑 En la puerta del paso 7: Mar recibe un correo real, lo lee en el móvil y se da de baja desde él.

### O · `cv-original` (RF-15.6 y RF-15.36 a 15.42; D-336, D-353) — carril A, ~2,5 días, 0 USD
Firmado por Mar el 11-dic (18:17, D-340), por su resumen de una página. El 12-dic Mar cambia la casilla por una pregunta
y firma esta versión (D-353).

- [x] T31 — Migración (`huella`, `clave_envuelta`; `ruta` sigue sin nulos, RF-18.13) y cifrado por archivo.
  - **Test:** cifrar y descifrar devuelve los mismos bytes; dos archivos iguales dan claves y cifrados distintos; sin
    la clave maestra o con otra, no abre; ni la clave maestra ni la del archivo en claro aparecen en la base.
  - **Hecho (12-dic; `tests/test_s15_t31_cifrado_archivo.py`):** migración `0063`; `cifrar_archivo` y
    `descifrar_archivo` en `horma/web/cifrado.py`.
- [x] T32 — Subida: huella, líneas quitadas sin guardar, `PUT …/original` y consentimiento (RF-15.6, RF-15.36 a 15.38).
  - **Test:** tras subir no queda archivo en disco y sí texto y huella; la respuesta trae las líneas quitadas y las
    bajas cambiadas, y ni la base ni el registro las tienen; con `PUT`, el archivo no contiene los bytes originales y hay
    un consentimiento `cv_original` con su texto; otro archivo da 409, y el documento de otra usuaria, 404; el repetido se
    detecta sin archivo y con `PUT` gana el original sin crear documento ni encolar `perfilar`; sin clave maestra, el
    documento queda leído, no se guarda el archivo y lo avisa.
  - **Hecho (12-dic; `tests/test_s15_t32_subida_sin_original.py`):** `/api/cv` y `/api/cv/lote` ya no escriben el archivo y
    `PUT /api/cv/{id}/original` lo guarda cifrado con su consentimiento. Los tests de antes, al día.
- [x] T33 — «Ver», «Descargar», «Borrar el original», retirada y ZIP (RF-15.39 a 15.41, RF-15.8).
  - **Test:** sin original, `/archivo` da 404 y «Ver» da el texto con su aviso; con él, PDF y páginas salen
    descifrados y con `no-store`; «Borrar el original» deja el texto; retirar el consentimiento borra todos al momento; otra usuaria no
    llega a nada; el ZIP lleva solo los guardados, sin `clave_envuelta`; borrar documento y cuenta no deja archivos.
  - **Hecho (12-dic; `tests/test_s15_t33_original.py`):** `horma/web/originales.py` (leer y borrar);
    `DELETE /api/cv/{id}/original`; `/archivo`, `/ver` y las páginas, descifrados en memoria; `/api/cv` da
    `tiene_original` y `original_legible`.
- [x] T34 — La pregunta, pantallas, textos y política (RF-15.6, 15.20, 15.37, 15.39, 15.42).
  - **Test:** la pregunta sale en las dos subidas, con alerta y sin ella; cerrar con Esc, con la X o recargar no guarda;
    sin alerta, nunca dice que no haya datos delicados; con varios archivos, una sola; tras «CV o carta», al final; sin «Descargar» donde no hay original; la política lo explica
    (versión única del paso 7 o nueva, D-311); capturas a 1280 y 390 px, en claro y en oscuro.
  - **Hecho (12-dic; `tests/test_s15_t34_pregunta.py`):** la pregunta (`preguntarOriginales` en `perfil.js`), la
    ficha, los avisos, «Tus consentimientos» y la política (sin versión nueva, D-311). Capturas a 1280 y 390 px,
    en claro y en oscuro, miradas.
- [x] T35 — Purga de los originales y de las líneas quitadas de antes (RF-15.42) y clave fuera de las copias (018, RF-18.14).
  - **Test:** el comando anota la huella, borra el archivo, vacía `lineas_quitadas` y repetido no falla; antes de él, un original de antes
    cuenta como sin original; la copia de prueba no contiene la clave maestra.
  - **Hecho (12-dic; `tests/test_s15_t35_purga.py`):** `python -m horma.web.services.purgar_originales` (sin `--borrar` solo cuenta),
    dentro del contenedor `api`. La clave fuera de las copias, en `tests/test_s18_servidor_docker.py` (la corre la CI).
    En la Horma local de Mar, ejecutado el 13-dic con su OK (T36).
- [x] T36 — 🛑 Cierre: Mar prueba en local (subir con y sin datos delicados, contestar las dos cosas, ver, borrar un original,
  retirar) y autoriza la purga de sus originales y sus líneas quitadas, donde estén (local o, tras la mudanza, producción); suite en verde, `specs/index.md` y PR.
  - **Prueba de Mar, hecha (13-dic, 10:16):** «he probado la subida del CV, todo bien». Recuento de la purga, sin borrar
    (13-dic, su Horma local): 3 originales y 0 documentos con líneas quitadas.
  - **Purga, hecha (13-dic):** OK de Mar a las 17:13 («si, borra») para esos 3 archivos. 3 originales borrados y 0 líneas;
    el recuento, a 0; los 3 documentos siguen en la base con el mismo texto. No se deshace. Suite en verde (CI de #170).
- [x] T38 — F27, tres arreglos pequeños (informe `f27-privacidad-seguridad`, H2, H3, H9; cambio pequeño, sin spec nueva).
  - **Test:** `cuenta.json` lleva el contacto (`test_f27_h2_descarga_contacto.py`) y el identificador de Google (D-368);
    el error de validación se vuelve a tapar antes del reintento y de `SalidaInvalida` (`test_f27_h3_reintento_tapado.py`, H10 en parte);
    un fallo al puntuar un dictado registra solo el tipo de error (`test_f27_h9_puntuar_sin_texto_en_el_registro.py`).
    **Hecho (15-dic):** probados sin base. Falta H10 entero (datos delicados y la vía de lotes), con H1.
- [x] T39 — F27 H7, teléfonos y usuarios que los marcadores no veían (informe `f27-privacidad-seguridad`; cambio pequeño, sin spec nueva).
  - **Test:** se tapan fijos con otras agrupaciones («91 123 45 67»), el prefijo 00 («0044 20 7946 0958») y «red: usuario»
    («github: luciafg», «@luciafg», «Telegram: luciafg»); no se tapan fechas, importes ni años («2019-2023»)
    (`test_f27_h7_marcadores_telefonos_usuarios.py`).
    **Hecho (15-dic):** `horma/llm/marcadores.py`; probado sin base. El código postal con barrio queda fuera (no se pidió).
- [x] T40 — F27 H10, la parte que no depende de H1 (informe `f27-privacidad-seguridad`; cambio pequeño, sin spec nueva).
  - **Test:** a cada agente del registro, lo delicado que el filtro detecta hoy ya filtrado no llega al modelo; una respuesta
    inválida con marcadores no devuelve al modelo el dato repuesto en el reintento ni en el error; la vía de lotes solo
    lleva el texto de la oferta, leído del catálogo con sesión de sistema (`test_f27_h10_agentes_delicados_reintento_lotes.py`).
    **Hecho (15-dic):** probados sin base; quitando el filtro, fallan 17. Falta, con H1, sembrar lo que H1 añada;
    y, con base, `lotes.peticiones` contra filas reales.
- [x] T41 — F27 H5, la baja cierra las otras sesiones y las tareas en curso (informe `f27-privacidad-seguridad`; cambio pequeño, sin spec nueva).
  - **Test:** con la baja pedida desde un navegador, otro con sesión abierta recibe 403 y sus pantallas van a «recuperar»;
    al recuperar, vuelve a entrar; otra usuaria no se ve afectada; una tarea en curso al pedir la baja no guarda su resultado
    y queda en error «cuenta cerrada» (`test_f27_h5_baja_cierra_otras_sesiones.py`).
    **Hecho (20-dic):** `usuaria_actual`, las pantallas y `_cerrar_tarea` leen `cuenta_cerrada` de la base; sin migración.
    Falla sin el cambio y pasa con él; `-k "s15 or worker or cola"`: 302 en verde.
- [x] T51 — **Fallo (20-dic, mudanza):** una sesión cuya usuaria ya no existe seguía abierta y se quedaba en bucle en «Ha
  cambiado la política de privacidad» (cambio pequeño, sin spec nueva).
  - **Test:** la API responde 401 y borra la sesión; las pantallas vuelven a la entrada, que enseña la portada
    (`test_s15_t51_sesion_sin_usuaria.py`). **Hecho (22-dic):** `usuaria_de_sesion` en `web/auth/sesion.py`.
- [x] T52 — «Sin conexión» no dejaba reintentar (20-dic, tras entrar con Google; no reproducido). Botón «Volver a
  intentarlo» (OK de Mar, 22-dic) y caché del service worker a `horma-v3` (`test_f6_rediseno.py`).

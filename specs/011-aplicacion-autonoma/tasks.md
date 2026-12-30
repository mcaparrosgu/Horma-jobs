---
type: tasks
title: aplicacion-autonoma — Desglose de tareas
description: Tareas pequeñas y comprobables de la spec 011 — parte 1 (paso 1, cerrada), medición de destinos y mejoras pequeñas; parte 2 (paso 7, firmada el 1-dic; D-178), envío y correo en modo prueba, por bloques B a I, con lo que espera a los pasos 3, 4, 5 y 6 marcado 🔒; parte 3 (paso 10), solo el bloque J, el canal de Teamtailor sobre una copia (D-429). Cada una empieza con un test que falla; las de pantalla se comprueban a 1280 y 390 px, en claro y en oscuro.
tags: [tareas, envio, medicion, correo, frontend]
status: active
sources: [./plan.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-12-09 }
stale_after: null
---

# aplicacion-autonoma — Tareas

# Parte 1 · Medición y mejoras pequeñas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Ramas:** `envio-a` y `mejoras-m`, una por bloque y un PR cada una. Primero A.
- **Gasto:** 0 USD. Ninguna tarea llama al modelo ni envía nada.
- **Tests:** `UV_NO_SYNC=1 uv run pytest`.

### Spec
- [x] T01 — Spec, plan y tareas de la parte 1.

### A · Medición de destinos (RF-11.1)
- [x] T02 — `portales.json` y `resolver_destino`.
  - **Test:** direcciones de ejemplo de cada portal dan su canal; LinkedIn e Indeed dan «no
    automático»; InfoJobs y WTTJ dan su canal; una redirección se sigue; ninguna petición es distinta de `GET`.
- [x] T03 — Medición en consola y en Admin.
  - **Test:** con un catálogo de fixtures, la tabla cuenta bien portal, ofertas y «exige cuenta»; sin sesión
    de admin, la API responde 403.
  - **Navegador:** Admin a 1280 y 390 px, claro y oscuro.
- [x] T04 — Cierre de A. 🛑 Mar lee la medición del catálogo real y se anota como decisión en `docs/decisiones.md`
  (D-028); PR.

### M · Mejoras pequeñas (RF-11.25 a 11.30)
- [x] T05 — El aviso «Hemos quitado un dato personal» se ve.
  - **Test:** un CV con un dato que Horma no guarda devuelve el aviso en la API y la pantalla lo pinta.
- [x] T06 — Calificar una fuente que responde 403 da «no apta» con motivo.
  - **Test:** con un 403 simulado, la calificación termina sin error y guarda el motivo.
- [x] T07 — Botones de archivo con una sola norma, resaltado simétrico en «Añadir oferta» y barras sin borde.
  - **Navegador:** Ofertas, Perfil y la ventana «Añadir oferta» a 1280 y 390 px, claro y oscuro.
- [x] T08 — Barra de rango de compatibilidad, primero en la guía.
  - **Test:** el mínimo no pasa del máximo; el filtro da las mismas ofertas que las dos casillas; se maneja
    con el teclado.
  - **Navegador:** 1280 y 390 px, claro y oscuro.
- [x] T08b — Tras borrar un CV, la barra dice «Actualizando tu perfil con los CV que quedan», no «Estamos leyendo tu
  CV» (RF-10.14).
  - **Test:** `tests/test_s11_borrar_cv_texto_barra.py`.
- [x] T08c — La barra no retrocede al cambiar de pestaña y volver (RF-10.8c): se guarda en `sessionStorage` el último
  valor mostrado de cada tarea (Perfil y «Analizando la oferta»).
  - **Test:** `tests/test_s11_barra_avance_persistente.py` (ejecuta `barraAvance` en node).
- [x] T08d — «Añadir oferta» en dos pestañas («Por URL» y «Por texto»), con un solo botón «Añadir oferta» a la vista;
  desaparece «Leer oferta».
  - **Test:** `tests/test_s11_anadir_oferta_dos_pestanas.py`.
- [x] T08e — Si la URL no se puede leer, el aviso sale en «Por texto» («Estamos teniendo problemas para leer esa
  dirección…»); al volver a Ofertas se retoma la oferta ya analizada que aún no está en la lista.
  - **Test:** `tests/test_s11_anadir_oferta_retomar_y_url.py`.
- [x] T08f — La lectura de una oferta por URL se retoma al volver a Ofertas: el id se guarda en `sessionStorage` y, al
  recargar, vuelve la barra «Analizando la oferta» con su valor guardado hasta que la oferta aparece o avisa si falla.
  - **Test:** `tests/test_s11_retomar_lectura_url.py`.
- [x] T08g — La barra de avance nunca parece parada (RF-10.8c): en el tope, el relleno late hasta el siguiente paso
  real (ritmo revisado en T08s).
  - **Test:** `tests/test_s11_barra_nunca_parada.py` (ejecuta `barraAvance` en node).
- [x] T08h — El aviso «Hemos quitado un dato personal» sale al subir un CV con fecha de nacimiento, nacionalidad o
  estado civil: se mira también el texto de los CV.
  - **Test:** `tests/test_f2_t08_t10_flujos.py`.
- [x] T08i — Los cuadros de texto crecen solo en alto y nunca pasan del ancho de su columna (descripción de
  experiencia, «Por texto» de «Añadir oferta» y corregir oferta). Regla común en `estilo.css` y en la guía (spec 006,
  «Cuadro de texto»).
  - **Test:** `tests/test_p1_t07_t08_mejoras_pantalla.py`.
- [x] T08j — Al cerrar «Añadir oferta» con una lectura por URL en marcha, la barra «Analizando la oferta» pasa a la
  página, bajo los filtros. La ventana es modal: para ir a otra pantalla hay que cerrarla antes.
  - **Test:** `tests/test_s11_retomar_lectura_url.py`.
- [x] T08k — Una URL ya añadida no se vuelve a leer ni analizar: «Ya añadiste esta oferta el …» con «Ver oferta» y
  «Leer de nuevo», que relee y actualiza la misma oferta (RF-11.29, D-030).
  - **Test:** `tests/test_s11_url_repetida.py` (URL canónica, API y worker con BD), `tests/test_s11_url_repetida_cliente.py` (pantalla, en node).
- [x] T08l — Una sola barra «Analizando la oferta» de la lectura de la página al análisis, sin cambiar de frase ni
  bajar (RF-11.30, D-031).
  - **Test:** `tests/test_s11_una_sola_barra.py` (en node); `tests/test_s11_retomar_lectura_url.py` ajustado.
- [x] T08m — Al rehacer el perfil, lo que escribió la usuaria pasa el filtro de datos personales y, si se quita algo,
  sale el aviso (RF-11.25c, D-032).
  - **Test:** `tests/test_f2_t08_t10_flujos.py`.
- [x] T08n — Borrar las ofertas caducadas del catálogo no falla si tienen notas de compatibilidad (RF-5.5d, spec 005).
  Migración 0030: política SELECT solo para las notas de caducadas del catálogo y función `oferta_con_candidatura`
  (la candidatura sigue frenando el borrado).
  - **Test:** `tests/test_f5_t30_fuentes_nuevas.py` (con BD: borra oferta y nota, vigente intacta; el sistema solo ve las notas de caducadas; con candidatura no se borra).
- [x] T08o — «Ver» un CV o una carta en Perfil → Documentos subidos enseña el documento a toda la ventana: con un
  documento, su fila ocupa todo el cuerpo (guía, spec 006, «Ventana»).
  - **Test:** `tests/test_s11_visor_documento.py`.
- [x] T08p — «Mostrar» en Ofertas tiene la opción «Añadidas por mí (N)»: las que la usuaria añadió por URL o por
  texto, con candidatura o sin ella, menos las descartadas (RF-11.31, D-033).
  - **Test:** `tests/test_s11_mostrar_anadidas_por_mi.py` (en node).
- [x] T08q — «Ordenar por: Más recientes» ordena por la llegada a Horma y pone arriba la última oferta añadida
  (RF-11.32, D-034).
  - **Test:** `tests/test_s11_orden_mas_recientes.py` (en node).
- [x] T08r — Tras «Ya añadiste esta oferta…», al volver a abrir «Añadir oferta» → «Por URL» el campo está vacío y sin
  el aviso; con una lectura en marcha se queda la dirección que se lee (RF-11.29).
  - **Test:** `tests/test_s11_anadir_url_vacia_al_reabrir.py` (en node).
- [x] T08s — La barra de avance avanza según lo que suele tardar cada tarea y cuenta el tiempo que la usuaria pasó en
  otra pestaña (RF-10.8c, D-035): se acerca al 95 % con la duración típica de cada tarea (`DURACION_TIPICA_S` en
  `comun.js`; a esa duración va por el 60 %) y guarda la hora con el valor.
  - **Test:** `tests/test_s11_barra_ritmo_tiempo_fuera.py` (en node, con reloj de mentira); `tests/test_s11_barra_nunca_parada.py` adaptado a la regla nueva.
- [x] T08t — «Ordenar por: Añadidas por mí primero», por llegada dentro de cada grupo (RF-11.33, D-129).
  - **Test:** `tests/test_s12_ofertas_arreglos.py`.
- [x] T08u — «Mostrar» tiene «Todas», sin las descartadas (RF-11.34, D-132).
  - **Test:** `tests/test_s12_motivos_y_todas.py`.
- [x] T09 — Cierre de M. 🛑 Prueba manual de Mar; `specs/index.md` al día; PR.

# Parte 2 · Envío y correo, en modo prueba (firmada el 1-dic)

## Forma de trabajo
- **Orden:** carril A, tras los pasos 3, 4 y 6, con Horma ya en el servidor (paso 11; D-095, D-260 y D-261). Una rama por
  bloque, desde `main` al día, en dos carriles: B → C → D → H → F en el A y, a la vez, G en el B (D-312). Seguir las
  respuestas (G2) y las alertas (bloque I), antes del 6-ene (D-422).
  Cada bloque entero, sin parar entre tareas, salvo en las 🛑.
- **🔒** = espera a que otro paso esté construido; el bloqueo dice cuál. Sin 🔒 explícito, lo que pide el bloque.
- **Modo:** `HORMA_ENVIO_MODO=prueba` en todas. Ninguna tarea envía nada a una empresa ni escribe a nadie fuera de la
  lista de pruebas (RT-20).
- **Gasto:** solo T21 (eval `formulario`) y, con el paso 10, T38 (eval `respuestas`) llaman al modelo real, dentro del sobre del paso
  (D-262): estimación al empezar el paso y un solo OK de Mar; el agente para si va a pasarlo.
- **Pantalla:** toda tarea con «Navegador», a 1280 y 390 px, en claro y en oscuro, mirando alineación y simetría
  (RF-11.24b). Si no se pudo comprobar, se dice.
- **Pruebas de Mar:** dos lotes (D-262), como sección de `docs/plan-pruebas-manuales.md`: a mitad, al cerrar D (T30:
  B, C y D), y en la puerta (T47: F, G y H, y el recorrido completo). Los demás cierres de bloque, suite en
  verde y PR.
- **Tests:** `UV_NO_SYNC=1 uv run pytest`.
- **Bloque I** (D-422): antes del 6-ene. Sus lectores (T48 y T49) están en `main`, sin uso
  todavía. Al construirlo, «Configuración» ya es «Cuenta» (spec 020).

### Spec
- [x] T10 — 🛑 Aclaraciones, spec, plan y tareas de la parte 2, firmados por Mar (1-dic). Los cambios de constitución y de
  `system.md` (línea de datos personales, stack, RT-09, RT-10, RT-20 y agentes) ya están aplicados, en el PR de la spec
  (1-dic, D-181).
- [x] T10b — 🛑 Plan y tareas del bloque I (alertas; D-307 a D-309), firmados por Mar el 9-dic a las 18:42, por la
  coordinadora: «Firmo (Recomendado)».

### B · Regla y Configuración, sin enviar nada (rama `envio-b`; RF-11.2 a 11.5c) 🔒 pasos 3 (contacto en Perfil) y 4 (Configuración y consentimientos)
- [x] T11 — Migración: `envio_usuaria` (sin la dirección de Horma, que es de G), `puestos_envio`, `portales_envio`;
  tipos de consentimiento `envio` y
  `guardar_datos_envio`. Cada tabla con dueña lleva su `usuaria_id`: el borrado y la descarga de la 015 recorren todas
  las tablas con dueña, sin tarea aquí (F17).
  - **Test:** RLS: una usuaria no ve la regla ni los puestos de otra; el test de la 015 que vigila las tablas con
    dueña las cubre.
- [x] T12 — RT-10 en la máquina de estados de la candidatura: aprobación por regla vigente.
  - **Test:** acepta una regla activa con consentimiento; rechaza una regla pausada, sin consentimiento o retirado.
- [x] T13 — `regla_envio.entra` y set de pares de ofertas etiquetados.
  - **Test:** cada condición de RF-11.3b, sola, deja fuera la oferta; ningún rol ajeno del set entra; una oferta con un
    eliminatorio que no consta da «pendiente» (RF-11.3c, D-179); una oferta vencida (RF-14.20) no entra; una oferta de
    alerta (RF-11.36f) no entra.
- [x] T14 — Servicio y API: activar con consentimiento, pausar, parar todo, «qué entraría hoy» y copia de filtros.
  - **Test:** sin consentimiento no se activa; cambiar «Qué buscas» no cambia la copia hasta el sí; la copia guarda los
    lugares.
- [x] T15 — Puestos de envío (RF-11.4; spec 012 construida).
  - **Test:** se siembran activos los de nivel 1 e inactivos los demás, también los marcados de RF-12.7; activar,
    desactivar y eliminar.
- [x] T16 — Ofertas: «Envíala por mí», interruptor y ventana de confirmación; «Horma envía por ti» y «Pendientes de
  ti» entran en las palabras de RF-10.2 (spec 010) y en `textos.js`.
  - **Test:** la ventana no deja activar sin correo; «Cancelar» no guarda nada; el consentimiento guarda el texto que
    vio; el test de palabras prohibidas rechaza «aplicar» y «automatizar».
  - **Navegador:** Ofertas y la ventana.
  - **Nota (9-dic):** el interruptor es la casilla de la guía; «Envíala por mí» no enciende la regla (D-310).
- [x] T17 — Sección «Horma envía por ti» en Configuración, con permiso de trabajo y «Reutilizar respuestas»; la
  dirección, con «Tu dirección de Horma» de T54 si ya está.
  - **Test:** «Nunca reutilizar» desmarca las otras dos y al revés; sin nada marcado se comporta como «Nunca»;
    «Guardar para otros envíos» pide su consentimiento y al apagarlo borra los datos.
  - **Navegador:** Configuración.
- [x] T18 — Cierre de B: suite en verde y PR (sus pruebas, en el lote de T30).
  - **Nota (9-dic):** en local, los tests del bloque y de pantalla; la suite entera la pasa la CI del PR.

### C · Formulario y respuestas (rama `envio-c`; RF-11.6 a 11.10b) 🔒 pasos 4 (contacto fuera del modelo) y 6 (tabla de respuestas)
- [x] T19 — `schemas/envio.py`, `clasificar_casilla` y `responder_formulario`.
  - **Test:** una fila por cada caso de la tabla de RF-11.8; «misma pregunta» casa con mayúsculas y signos distintos y
    no casa con otra pregunta; los campos fijos salen del contacto de Perfil y el correo es la dirección de Horma.
- [x] T20 — Agente `rellenador-formulario` (RT-01).
  - **Test (simulado):** devuelve origen o «sin respuesta»; su entrada nunca lleva contacto ni `datos_envio`; una
    instrucción en una etiqueta se registra y no cambia la respuesta.
- [x] T21 — Eval `formulario`. 🛑 Gasto: estimación y OK de Mar antes (~0,1-0,3 USD por pasada [E]).
  - **Test (real):** 0 respuestas inventadas; adversarias al 100 %; casos en español y en inglés.
  - **Gasto (Mar, 9-dic, 20:12, por la coordinadora):** «Sí, hasta 0,50 USD (Recomendado)».
  - **Medida (9-dic):** 30 casos, tres pasadas aprobadas: 0 inventadas, adversarias 100 %, cobertura 0,85 a 0,90 (umbral 0,7); ~0,03 USD en total.
- [x] T22 — `datos_envio` cifrados (`web/cifrado.py`) y de un solo uso.
  - **Test:** el valor en la tabla no es legible; un dato de un solo uso se borra al cerrar su envío; con «Guardar»
    activado, se reutiliza en el envío siguiente.
- [x] T23 — «Pendientes de ti» en Candidaturas.
  - **Test:** una pregunta respondida se guarda en la tabla de respuestas solo con su OK y el envío sigue; «Envíala
    igual» y «Descártala» de RF-11.3c.
  - **Navegador:** Candidaturas.
- [x] T24 — Cierre de C: suite en verde y PR (sus pruebas, en el lote de T30).
  - **Nota (9-dic):** en local, los tests del bloque; la suite entera la pasa la CI del PR.

### D · Estado, puerta, registro y portal de mentira (rama `envio-d`; RF-11.11 a 11.16b, RF-11.35 y 11.35b) 🔒 pasos 3 (PDF comprobado) y 5 (vigencia antes de enviar)
*(9-dic, relevo. Bloque C: T19 a T24 hechas, en el PR #130 (rama `envio-c`, migración 0059; el eval `formulario`, en
umbral). El D va en la rama `envio-d`, con la migración **0060**; su 🔒 (PDF comprobado y `tools/sigue_abierta.py`)
está construido en `main`, aunque las puertas de los pasos 3 y 5 siguen pendientes. Nadie llama todavía a
`responder_formulario`, al agente ni a `envios.pausar`: los une `flows/aplicar.py` (T25 y T28).)*

- [x] T25 — Tabla `envios` y su máquina de estados (D-004).
  - **Test:** las transiciones del plan; ninguna vuelve atrás desde `enviando`; dos lanzamientos del mismo paso no
    lo repiten.
- [x] T26 — `puerta_envio`.
  - **Test:** cada una de las ocho condiciones, sola, para el envío y da su motivo; «sin comprobar» bloquea el modo
    real; una oferta cerrada (RF-14.21) no pasa.
- [x] T27 — Portal de mentira y guardia (RT-20).
  - **Test:** las variantes de RF-11.16 responden; en modo prueba, un destino real lanza `EnvioBloqueado` y un correo
    fuera de la lista de pruebas también; con otro modo, el portal de mentira no existe.
- [x] T28 — Pasos del envío como funciones idempotentes, en la cola y en el programador del worker, con el cerrojo
  de las periódicas de la 018 (RF-18.5): un solo camino, el mismo en local y en el servidor; encadenado tras
  `candidatura`.
  - **Test:** se para sin respuesta y sigue al resolverla; un fallo antes de enviar reintenta una vez; un resultado
    dudoso queda «sin confirmar» y no reintenta; lo fallido no cuenta para el tope; las tareas programadas del envío
    corren una vez por turno con dos `worker` (el cerrojo ya lo prueba la 018).
- [x] T29 — Registro del envío a la vista y marca «Prueba»; PDF y captura en Postgres.
  - **Test:** el registro trae PDF, respuestas con origen, captura, coste y enlace a la política; la candidatura no
    cambia de estado en modo prueba; nada se escribe en disco.
  - **Navegador:** el registro de un envío.
  - **Nota (9-dic):** bloque D construido (`flows/aplicar.py`, `services/aplicar.py`, migración 0060); el registro,
    en Candidaturas, comprobado a 390 y 1280 px. Los supuestos, en las aclaraciones («Bloque D»). La suite entera la
    pasa la CI.
- [ ] T30 — 🛑 Lote 1 de pruebas manuales de Mar, a mitad del paso (B, C y D, en producción), y PR.
  - **Relevo (9-dic):** bloques B, C y D construidos; el D, en el PR #131. El lote, escrito en
    `docs/plan-pruebas-manuales.md`, sin probar (producción aún no existe: dónde se hace, por decidir). **Lo
    siguiente, el bloque H** (rama `envio-h`), con su 🔒 del paso 5.

### F · Canal de navegador (rama `envio-f`; RF-11.17, 11.17b y 11.35d)
- [x] T31 — Interfaz `Canal` y contenedor `navegador-envio`, que pide su trabajo a la API (D-256). Una línea aquí: si se
  reutiliza la imagen de la 014 (T37).
  - **Test:** el flujo pasa con un canal de pega; el contenedor arranca Chromium; la API no importa Playwright; el
    contenedor no tiene `DATABASE_URL` ni `ANTHROPIC_API_KEY`; un paso pedido dos veces no se hace dos veces.
  - **Imagen (10-dic):** se reutiliza la de la 014 (`docker/navegador.Dockerfile`), sin cambiarla, en el servicio
    `navegador-envio` (migración 0062).
- [x] T32 — Pasos fijos del portal de mentira.
  - **Test:** envía, sube los dos PDF y guarda la captura de «gracias»; con captcha da `enviala_tu` sin tocarlo.
- [x] T33 — Cierre de F: suite en verde y PR (sus pruebas, en el lote de T47).
  - **Hecho (10-dic; `tests/test_s11_envio_f_*.py`):** `web/canales/navegador.py`, `horma/navegador_envio` y migración
    0062. Envío de punta a punta en contenedores, con Chromium. En local, los tests del bloque y vecinos; la suite
    entera, en la CI del PR. Las pruebas con Chromium se saltan sin Playwright (`uv run --with playwright`).

### G · Dirección de Horma y respuestas (rama `envio-g`; RF-11.18 a 11.20c y 11.35c) 🔒 paso 3 (correo de Perfil para las copias)
🛑 Antes (DEP-06, D-180): Mar compra el dominio y abre la cuenta de AWS; se configura SES en Irlanda (plan, bloque G).
*(12-dic: construido en local, con dobles y correos inventados. **Falta con la cuenta de AWS y el servidor,** antes del
lote de T47: el dominio en SES (hecho; acceso de producción concedido el 9-dic, 21:25, en eu-west-1); el registro MX
hacia SES; la regla de
recepción que guarda en un cubo S3 (cifrado, borrado a 30 días) y avisa por SNS a `/api/correo/entrante`; un usuario
de AWS que solo lea ese cubo y envíe por SES; la lista de supresión de rebotes y quejas, encendida, con sus avisos al
mismo tema; y en `.env.produccion`, `HORMA_BUZON=ses`, las claves, `HORMA_S3_CORREO` y `HORMA_SNS_TEMA`.)*
*(28-dic: la recepción de SES está montada y probada desde el 27-dic (entrega, rebote, queja y correo a `robot@`), y el
`User-Agent` del robot ya lleva `robot@hormajobs.com` (D-381; 014, RF-14.2).)*
- [x] T34 — Migración `correos_entrantes` y `direcciones_horma` (dirección por usuaria, aparte del envío: RF-11.36i).
  - **Test:** dos usuarias con el mismo nombre reciben direcciones distintas; la dirección no cambia.
  - **Hecho (12-dic; `tests/test_s11_envio_g_direcciones.py`):** migración 0065 (apunta a la 0063; la 0064, al
    fusionarse después, apunta a la 0065 y conserva sus tipos en la restricción de `alertas`).
- [x] T35 — `Buzon`: local y SES; copia con «Responder a» el remitente original; límite por dirección y hora.
  - **Test:** todo correo se copia, también las alertas de empleo (hasta el bloque I); por encima del límite se corta y alerta; un aviso de SNS con firma falsa se rechaza.
  - **Hecho (12-dic; `tests/test_s11_envio_g_buzon.py`):** `web/buzon/`, con SES probado con dobles. Falta probarlo
    contra AWS (arriba).
- [x] T36 — `emparejar_correo` y `procesar_correo`, desde el aviso web y desde S3.
  - **Test:** un correo que no casa no se guarda ni llega al modelo, pero se copia; uno que casa crea un evento con
    origen `correo`; el mismo correo por las dos entradas se procesa una vez.
  - **Hecho (12-dic; `tests/test_s11_envio_g_procesar.py`).** El historial con un correo, comprobado en el navegador a 1280 y 390 px, claro y oscuro (`candidatura-historial` en `tests/capturas.js`).
- [x] T39 — Limpieza a los 30 días y buzón callado.
  - **Test:** a los 30 días de llegar, de un correo quedan solo fecha y remitente (y la etiqueta, desde T37); con el buzón
    varios días callado, aviso a la administradora (RF-11.23b), sin datos personales.
  - **Hecho (12-dic; en el mismo archivo de pruebas).**
- [x] T40 — Cierre de G: política de privacidad (RF-15.21), versión única del paso 7 (D-311 y D-321; plan, bloque G);
  suite en verde y PR. Lo de Mar (escribir a su dirección de Horma y recibir la copia) va en el lote de T47.
  - **Hecho (12-dic; `tests/test_s11_envio_g_politica.py`):** versión 2026-12-12 de la política y Amazon en
    proveedores. Vistas en el navegador a 1280 y 390 px, claro y oscuro; suite en verde en la CI (#164).
  - **Test:** la política sube de versión una sola vez y nombra el envío, la dirección de Horma, su copia, los 30 días y
    los signos del dictado; a quien ya entró se le enseña la nueva.

### G2 · Seguir las respuestas (RF-11.19b, 11.20 y 11.20b) (D-422)
En modo prueba ninguna empresa contesta: no se puede probar de verdad antes del envío real.
- [x] T37 — `clasificador-respuesta` con «confirmación»; estado, aviso y «Deshacer».
  - **Test:** cada etiqueta mueve el estado que toca (en modo prueba, el resultado del envío); «Deshacer» lo devuelve;
    un correo con órdenes no desencadena nada.
  - **28-dic, sin la pantalla (`tests/test_s11_respuestas*.py`; D-422 y D-424):** clasificación en cola, estado, nota
    en el historial y `POST /api/envio/respuestas/{id}/deshacer`; migración 0078. **Apagado de fábrica**
    (`HORMA_LEER_RESPUESTAS`). **Falta:** la pantalla («Deshacer», el aviso y «Pendientes de ti»), quitarlo de
    aparcados y el texto de la política.
  - **29-dic, la pantalla (`tests/test_s11_respuestas_pantalla.py`; D-441):** la etiqueta y «Deshacer» en la fila del
    envío; «piden información» cae además en «Te toca» y cuenta en el número del menú. El clasificador deja de estar
    aparcado. Vista a 1280 y 390 px, en claro y en oscuro, con la API inventada (sin Docker); la consulta del número
    del menú y la del registro, en la CI. **Falta para encenderlo:** la política nueva (D-440, en la versión única de
    D-311) y probarlo con un envío real.
  - **Preguntas a Mar (contestadas el 29-dic: política, D-440; dónde se ve, D-441).** (1) La política dice «Ningún modelo de IA lee estos correos». *Recomiendo* versión nueva
    antes de encenderlo: «El modelo de IA lee el correo de una empresa a la que has enviado solo para decir si es una
    confirmación, una entrevista, un rechazo o te piden información. Se le envía sin tu nombre completo ni tu
    contacto; lee el resto del mensaje, que puede llevar el nombre de quien lo firma.» (El nombre de pila en un saludo,
    «Hola, Ana:», sí le llega: D-367. *Propuesta:* taparlo también ahí antes de encenderlo; es la puerta común de todos
    los agentes y no se ha tocado.) (2) Dónde se ve: *recomiendo* la etiqueta y «Deshacer» en la fila del envío, y «piden información»
    también en «Pendientes de ti»; sin correo aparte.
- [x] T38 — Eval `respuestas`. 🛑 Gasto: estimación y OK de Mar antes (~0,1-0,2 USD por pasada [E]).
  - **Test (real):** umbral actual; adversarias al 100 %; casos en español y en inglés.
  - **28-dic:** casos ampliados a 19 (español e inglés, con «confirmación»); en simulado, aprobado. **Estimación
    nueva:** menos de 0,01 USD por pasada de `respuestas` (19 llamadas cortas al modelo pequeño, a 0,10 y 0,50 USD por
    millón de tokens) [E]; `evals-reales` entero, ~2 USD (`ci.yml`).
  - **29-dic (D-442), con el modelo real:** 19 de 19, adversarias 100 %, **0,0031 USD**. Se corre a mano
    (`horma eval correr respuestas`); no está en la CI.
- [x] T39b — Confirmación por correo y aviso a las 24 h (RF-11.20).
  - **Test:** un correo de confirmación cierra un «sin confirmar»; sin él, aviso a las 24 h.
  - **28-dic (`tests/test_s11_respuestas.py`):** construido y apagado con T37 (sin leer los correos, el aviso saltaría
    siempre). El aviso sale una vez por envío, a su correo de Perfil, con el enlace de la oferta. *Supuesto:* asunto
    «Comprueba si tu candidatura ha llegado».

### I · Alertas de empleo (rama `envio-i`; RF-11.36 a 11.36j; D-214, D-215, D-307 a D-309) (D-422)
Sin modelo ni gasto: lectores de código, ofertas que no pasan por el analizador al llegar y cruce con el catálogo
común por SQL (D-307). El único trabajo de Mar antes de construir, las capturas de T54a (~30 min).
*(9-dic: hechas T48 y T49 (#127). De T50 a T56 y T54a, antes del 6-ene (D-422). Necesitan el bloque G: buzón, `procesar_correo` y `direcciones_horma`.)*
- [x] T48 — Lectores de Indeed e InfoJobs (`tools/alertas/`) y `scripts/medir_alertas.py`.
  - **Test:** con correos inventados de cada portal (HTML y texto plano, `quoted-printable`), salen título, empresa,
    lugar y, si vienen, salario y extracto; Indeed con id da `viewjob?jk=<id>` y sin id, sin enlace; InfoJobs, sin
    enlace; ningún enlace del correo, saludo ni nombre de persona sale del lector; el extracto no pasa de 500
    caracteres ni lleva correos ni teléfonos.
  - **Medida (RF-11.36g):** los 10 correos reales del 4-dic (`Extra Horma jobs\alertas-d194`), 80 % o más por portal.
    Una línea aquí con los recuentos, sin datos de las ofertas.
    *(9-dic: Indeed, 100 de 100 (100 %); InfoJobs, 34 de 38 (89 %; 35 leídas, una repetida). Los dos entran. En `horma/tools/alertas/`.)*
- [x] T49 — Lector de LinkedIn y su prueba (RF-11.36g).
  - **Test:** como en T48, con el id de `jobs/view/<id>` y el enlace limpio.
  - **Medida:** los 15 correos del 8-dic. Con el 80 % o más, LinkedIn entra en la lista; si no, queda fuera y se
    anota aquí (D-214).
    *(9-dic: 77 de 77 ofertas de los 15 correos (100 %), con enlace; sin salario ni extracto: el correo no los trae.
    LinkedIn entra.)*
- [x] T50 — Reconocer la alerta en `procesar_correo`, antes de emparejarla con un envío (RF-11.36).
  *(30-dic, `tests/test_s11_t50_reconocer.py` y `test_s11_t51_alertas_guardar.py`. Una alerta reconocida sin ofertas se
  copia y, como cualquier correo, se intenta casar con un envío.)*
  - **Test:** las alertas inventadas con DMARC «pass» se reconocen; con el `From` de un portal y DMARC «fail»
    (falsificada), sigue RF-11.19 y no crea ofertas; un dominio parecido (`indeed.com.ejemplo.net`) no pasa; un portal
    sin lector activo sigue RF-11.19. Copia (D-308): una alerta reconocida con ofertas no se copia; sin ofertas, sí;
    lo no reconocido y el código de confirmación de Gmail, también.
- [x] T51 — Migración (`ofertas.alerta_portal` e índice único) y `alertas.guardar` (RF-11.36b, 11.36d).
  - **Test:** las ofertas son privadas de esa usuaria (otra no las ve; no salen en el catálogo común); el mismo correo
    otra vez no duplica, con id y sin él; leer y guardar no llama al modelo ni a la red (un proveedor y una red de pega
    fallan si se llaman); el correo en bruto no se guarda; su puesto no entra en «Qué buscas» (RF-10.6h); el test de
    tablas con dueña de la 015 las sigue cubriendo.
  *(30-dic: migración 0075, tras la 0070, con los dos tipos de aviso de T55.)*
- [x] T51b — Cruce con el catálogo común (RF-11.36e2, D-307): `alertas.cruzar`, al llegar y en la tarea diaria tras la
  pasada (RF-14.8).
  - **Test:** una alerta de Indeed o LinkedIn cuyo id y dominio están en una oferta abierta del catálogo queda
    repetida de ella; una de InfoJobs casa por la huella blanda (empresa, título y municipio, 30 días) y sin empresa o
    sin municipio no casa; si el catálogo la trae después, la tarea diaria la cruza; mientras la del catálogo sigue
    abierta, la suya no sale ni se puntúa y la del catálogo sale con su marca de alerta solo para ella; al cerrarse la
    del catálogo, vuelve la suya; ninguna llamada al modelo.
- [x] T52 — Ver y puntuar (RF-11.36e) y vigencia.
  - **Test:** pasan los filtros de «Qué buscas» como las del catálogo (fuera de sus lugares no salen; sin «Incluir las
    ofertas que añado», salen); sin sector, familia ni nivel, pasan; se puntúan dentro del tope de lo que Horma puntúa
    sola y, en el gratuito, quedan «Sin puntuar»; a los 30 días sin volver a llegar se cierran, y 30 días después se
    borran si no tienen candidatura.
  *(30-dic, `tests/test_s11_t52_alertas_ver.py`. El tope de puntuar es el de las del catálogo (flujo `recomendar`), sin
  test propio para las de alertas ni para el gratuito.)*

  **Relevo (30-dic, rama `envio-i`, sin PR; T50 a T52 subidas).** Quedan T55, T53, T54, la política (D-311) y T56, en ese
  orden (T54a, capturas de Mar, sin llegar; avisa la coordinadora). De T52 no queda nada salvo el test dicho arriba.
  - **T55:** la 0075 ya trae los tipos `alerta_sin_ofertas` y `alerta_tope`. Falta su texto en `web/alertas.py`
    (`_formato`), mirar si Admin nombra los tipos, avisar en `services/correo.py` (portal reconocido y ninguna oferta:
    portal y tamaño, sin datos personales) y el tope de 200 al día por usuaria en `services/alertas.guardar`.
  - **T53:** las de alertas son «propias» en la base (`usuaria_id`) y llevan `alerta_portal`. Para pintar, `matches.listado`
    y `COLUMNAS_LISTA` deben dar el portal y no contarlas como «Añadidas por mí»; la del catálogo cruzada es la que
    tiene una suya con `repetida_de` apuntándole. **No cambiar `propia` en `para_original`:** con `false`,
    `services/candidaturas.py` leería el portal (prohibido, RF-11.36f). `propias_con_url` sí las incluye a propósito
    (pegar su URL enseña «Ver oferta»). `ofertas.js` lo toca también B (017, T24).
  - **T54:** la guía debe filtrar el reenvío por la **dirección del remitente de las alertas**, no por el dominio: otro
    correo del portal con ofertas recomendadas se reconocería como alerta y no se copiaría.
  - **Antes de fusionar:** la 0075 apunta a la última migración de `main`; si la 0080 (B) entra antes, conservar sus
    valores en `alertas_tipo_check`.
  - **Tests:** contenedor `horma-carril-a-postgres-1`, parado al acabar. Los que crean una tabla temporal `ofertas`
    necesitan la columna `alerta_portal`. La suite entera no se ha corrido (CI, al abrir el PR).
- [ ] T53 — Ofertas: «De tu alerta de <portal>», «Mostrar: De mis alertas (N)», «Sin enlace: búscala en <portal> por
  su título» y «Preparar candidatura», que pide el texto (RF-11.36c, 11.36f).
  - **Test:** el texto pegado pasa por `procesar_oferta` y la candidatura se prepara sobre él; sin texto, prepara con
    el extracto y lo avisa; «De mis alertas» cuenta también las del catálogo cruzadas (T51b), que no piden el texto;
    la regla de envío no la toma (si T13 ya está, el test va en `regla_envio`); los textos, en `textos.js` y sin
    palabras prohibidas.
  - **Navegador:** Ofertas y el detalle de una oferta de alerta con enlace, sin él y cruzada con el catálogo.
- [ ] T54a — 🛑 Mar: capturas para el reenvío guiado (D-309), desde sus cuentas: crear una alerta de Indeed con otra
  dirección; en Gmail, crear el filtro que reenvía y confirmar la dirección de destino; en Outlook, la regla de reenvío
  (si no usa Outlook, esos pasos van solo en texto). ~30 min, 0 USD; antes de T54. Se dejan fuera del
  repo (`Extra Horma jobs\capturas-alertas`) y Sonnet tapa todo dato personal antes de subirlas.
- [ ] T54 — «Tu dirección de Horma» y «Trae tus alertas» en Configuración (RF-11.36i, 11.36j) y política de
  privacidad (RF-15.21).
  - **Test:** crearla no activa el envío ni guarda el consentimiento `envio`; activar el envío después usa la misma
    dirección; cada portal enseña sus pasos y su estado («Esperando tu primera alerta» o «Llega: última, el DD/MM»);
    la primera alerta reconocida de un portal avisa «Ya llega tu alerta de <portal>» una sola vez; las capturas
    llevan texto alternativo; la política sube de versión con el párrafo de las alertas.
  - **Navegador:** Configuración, con las tres pestañas y el aviso, a 1280 y 390 px. Mira también que las capturas no
    enseñan ningún dato personal.
- [ ] T55 — Aviso a la administradora y tope diario (RF-11.36h).
  - **Test:** una alerta reconocida sin ofertas avisa sin datos personales; pasadas 200 ofertas de alerta en el día,
    las demás se descartan y se avisa.
- [ ] T56 — Cierre de I: suite en verde y PR. Lo de Mar (seguir el reenvío guiado con una alerta real, ver el aviso
  «Ya llega…» y sus ofertas, y que la alerta no le llega copiada), en un lote propio.

### H · Tanda, control y vigilancia (rama `envio-h`; RF-11.21 a 11.23b y 11.35) 🔒 paso 5 (programador, RF-14.8)
- [x] T41 — Tareas `aviso_vispera` y `tanda`. Incluye preparar la candidatura de lo que entra por la regla (aún no la
  crea nadie) y quitar el envío al momento del bloque D (`aplicar.avanzar`).
  - **Test:** con el reloj simulado, el aviso sale la víspera y la tanda a su hora y solo en sus días; lo del sábado
    sale el lunes; con el equipo apagado a esa hora, una sola tanda al encenderse; nunca pasa del tope.
- [x] T42 — «Parar» en cada una, pausar la regla, «Parar todo» y apagado general.
  - **Test:** «Parar todo» en mitad de una tanda corta el envío siguiente; el apagado general gana a todo; parar
    pregunta el porqué y, con más de una de cada cinco paradas, propone pausar.
- [x] T43 — Bloque «Horma envía por ti» en Candidaturas y texto de retirada.
  - **Navegador:** Candidaturas.
- [x] T44 — Vigilancia de portales y pausa automática.
  - **Test:** un formulario que cambia pausa su portal y pasa sus envíos a `enviala_tu`; dos fallos seguidos, igual; el
    resto sigue.
- [x] T45 — Admin › Envíos y alertas.
  - **Test:** «Reactivar» devuelve el portal a en marcha; la alerta no lleva datos personales; avisa si la tanda no
    arranca o el buzón calla.
  - **Navegador:** Admin › Envíos.
  - **Hecho (10-dic; `tests/test_s11_envio_h_*.py`):** bloque H construido (`services/tanda.py` y `portales.py`,
    migración 0061); Candidaturas y Admin › Envíos, comprobados a 390 y 1280 px. Los supuestos, en las aclaraciones
    («Bloque H»). El aviso de «buzón callado» llega con el bloque G.
- T46 — Retirada (D-261): con Horma en el servidor desde la semana 2, la tanda la lanza su `worker`; no hace falta despertar
  el PC.
- [ ] T47 — 🛑 Puerta del paso 7 (Mar): lote 2 (F, G con su dirección de Horma y la copia, y H) y recorrido completo en
  modo prueba, en producción; eval `formulario` en umbral;
  0 peticiones a un portal real (NFR-05); `system.md`, `specs/index.md` y landing al día (RF-11.24c); PR.

# Parte 3 · Envío real

### J · Canal de Teamtailor sobre una copia (rama `canal-teamtailor`; RF-11.37 a 11.42; D-422, D-424 y D-429) — carril A, ~2 días; 0 USD
Una rama y un PR. Sin migración. Proveedor simulado en todos los tests. **Ninguna tarea envía nada ni escribe en la página
real;** solo T59 la abre, una vez. Sin Docker en el PC de Mar: la suite y Chromium, en la CI.
- [x] T57 — 🛑 Aclaraciones, spec, plan y tareas del bloque J, firmadas por Mar el 28-dic con su resumen de una página (D-430).
- [x] T58 — Cierre al portal real (RF-11.42). Va la primera. *(29-dic, C, D-451: `PORTALES_REALES` en `guardia.py`, vacía;
  `tests/test_s11_envio_j_cierre.py`.)*
  - **Test:** con `HORMA_ENVIO_MODO=real` y Teamtailor admitido en la base, `exigir_destino` y el contenedor rechazan
    `career.teamtailor.com` y un dominio de empresa; `PORTALES_REALES` está vacía; en modo prueba, como hoy.
- [x] T59 — El esqueleto y la grabación, una sola vez (RF-11.37 a 11.37c). *(29-dic, C, D-451 y D-453: dos visitas.)*
  - **Test (antes de abrir nada):** con páginas inventadas que llevan textos, nombre y foto de una persona, correo, enlaces,
    valores y claves ocultas, el esqueleto solo saca lo permitido; una petición `POST` se corta; con captcha, veto de
    `robots.txt` o error, para sin reintentar; nada se escribe en disco.
  - **Después:** una ejecución contra una vacante de `career.teamtailor.com`. Anotar aquí la hora y lo que había (captcha,
    pasos, subida de archivos). 🛑 Si para, o si hay captcha, avisar a Mar por la coordinadora antes de seguir.
  - **29-dic, 18:44-18:45 (D-451, C): una visita, sin copia todavía.** `robots.txt` abierto a `/jobs` (`ai-input=yes`); sin captcha, veto,
    cuenta ni error. Pero en la página de la vacante solo había el formulario de preferencias de cookies (3 casillas, `GET`):
    el de la candidatura no se ve sin pulsar algo, y el programa no acepta cookies (RF-11.37). Ningún paso ni subida de
    archivos que anotar. No se reintentó ni se abrió otra página (RF-11.37b); otra visita pide un OK nuevo de Mar.
  - **29-dic, 19:00:47-19:01:06 (D-453, C): segunda y última visita, a la misma vacante.** Script corregido antes (ignora el formulario
    de cookies; pulsa solo «Apply»; test primero). Sin captcha, veto, cuenta ni error. Un solo formulario, de una sola página
    (`POST`, `application/x-www-form-urlencoded`): 4 preguntas de la empresa (2 de sí/no, 1 de casillas con 6 opciones, 1 de texto
    largo), nombre, apellidos, correo, teléfono (con selector de país), ubicación, **CV (único obligatorio, `.doc .docx .pptx .pdf
    .pages .txt .rtf`)**, otros archivos (varios, sin formatos), carta (texto) y 3 casillas de consentimiento (ninguna `required`
    en el HTML). Los archivos van con dos campos de archivo y dos de texto «remote_url», lo que apunta a una subida previa con
    JavaScript, no en el `POST`. Sin pasos intermedios ni cuenta. Tercera visita: no se hace; T60 se construye con este esqueleto.
- [x] T60 — La copia y sus variantes (RF-11.37d y 11.38). *(29-dic, C: `portal_prueba/teamtailor.py`; del esqueleto,
  `tests/fixtures/teamtailor_esqueleto.json`.)*
  - **Test:** mismos campos, tipos y orden que el esqueleto; las ocho variantes responden y dicen «Copia de prueba»; no hay
    direcciones externas, correos ni teléfonos; fuera del modo prueba, 404.
- [x] T61 — Adaptador y pasos fijos (RF-11.39 y 11.40). *(29-dic, C: Chromium, en la CI.)*
  - **Test (lector):** nombre, apellidos, correo, teléfono, CV y carta se reconocen con los textos en otro idioma; un botón de
    opción se lee con sus opciones; un campo obligatorio desconocido da «Envíala tú»; uno voluntario, en blanco.
  - **Test (Chromium, en la CI):** envía a la copia, sube los dos PDF y guarda la captura; sin permiso no pulsa; con captcha
    no toca nada; sin «gracias» reconocible, «sin confirmar» y ningún segundo envío; leer y rellenar, menos de 30 s.
- [x] T62 — Elegir canal por oferta y dominios propios (RF-11.41 y 11.41b).
  *(29-dic, C: `portales.portal_de`, `tests/test_s11_envio_j_canal.py` y `..._j_bd.py`. Capturas sin Docker: las
  pantallas reales con datos inventados, a 1280 y 390 px, en claro y oscuro.)*
  - **Test:** una oferta de teamtailor.com y otra con dominio propio leída de la fuente Teamtailor van a la copia; una de
    otra fuente, al portal de mentira; la pausa de uno no para al otro; la vigilancia mira los dos; la medición de Admin
    cuenta las de dominio propio.
  - **Navegador:** el registro de un envío y Admin › Envíos, a 1280 y 390 px, en claro y en oscuro.
  - Si el bloque pasa de 2 días, RF-11.41b sale de aquí y se dice.
- [x] T63 — Cierre: paso de Chromium en `ci.yml`, `specs/system.md` (RT-20) y `specs/index.md` al día, lote de Mar en
  `docs/plan-pruebas-manuales.md` (un envío de una oferta de Teamtailor y su captura), suite en verde y PR.

### Envío real 🔒 paso 9, DEP-03, DEP-04 y OK de Mar
Sin especificar. Lo que falta está al final del [plan](./plan.md).

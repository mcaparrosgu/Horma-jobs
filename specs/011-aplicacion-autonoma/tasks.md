---
type: tasks
title: aplicacion-autonoma — Desglose de tareas
description: Tareas pequeñas y comprobables de la parte 1 de la spec 011 (paso 1 del PRD) — medición de destinos y mejoras pequeñas. Cada una empieza con un test que falla; las de pantalla se comprueban a 1280 y 390 px, en claro y en oscuro.
tags: [tareas, envio, medicion, frontend]
status: active
sources: [./plan.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-11-25 }
stale_after: null
---

# aplicacion-autonoma — Tareas (parte 1)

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

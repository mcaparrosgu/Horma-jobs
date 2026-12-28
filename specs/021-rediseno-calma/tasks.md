---
type: tasks
title: Rediseño «Calma» y «Avísame» — Desglose de tareas
description: Tareas de la spec 021 (paso 13 del PRD), una por bloque o menos, cada una publicable sola y con sus tests, del 24-dic al 3-ene, con un solo lote de pruebas de Mar.
tags: [tareas, frontend, rediseno, correo, privacidad]
status: active
sources: [./plan.md]
generated: { at: 2026-12-23 }
verified: { by: human, at: 2026-12-23 }
stale_after: null
---

# Rediseño «Calma» y «Avísame» — Tareas

El estado está en [specs/index.md](../index.md); aquí solo van las casillas.

## Forma de trabajo
- **Orden, ramas y cruces:** en el [plan](./plan.md). Un PR por rama, desde `main` al día, con `condiciones` (#40) e
  `ingesta-datos` (#39) ya dentro.
- **Cada tarea:** primero el test que falla. En local, solo los tests de la tarea; la suite entera, en la CI.
- **Toda tarea de pantalla** se da por hecha con `node tests/capturas.js` a 1280 y 390 px, en claro y en oscuro, mirando
  alineación y simetría, y con `AUDITORIA=1` sin fallos. Sus casos nuevos entran en `capturas.js` en la misma tarea.
- **Lo sustituido se borra en el mismo PR:** estilos, funciones, textos y tests que ya no se usan.
- **Textos legales:** los de RF-21.60 no cambian de contenido. Un test por pantalla compara el texto con el de antes y su
  sitio (antes del botón).
- **Gasto:** 0 USD. **Pruebas manuales (D-262):** un solo lote, en T14.

### Spec
- [x] T00 — 🛑 Aclaraciones, spec, plan y tareas, firmadas por Mar el 23-dic, por su resumen de una página (D-401).

### B · `rediseno-base` · 24-dic
- [x] T01 — Base visual (RF-21.1 a 21.9) y muestra del acento.
  1. Tokens: `--accent` y `--accent-strong`, y los que hoy repiten el color (`--bar-fill`, `--tab-active-bg`…) derivados de
     ellos con `var()`; los cuatro radios, la sombra, el borde de panel y la escala de letra. Claro y oscuro.
  2. Componentes de hoy con los tokens nuevos, `theme-color` y `manifest.webmanifest`. La pista de las barras, más clara:
     el relleno se separa de ella al menos 3:1.
  3. Aviso de error (RF-21.7).
  4. Muestra: `ACENTO=cian node tests/capturas.js ofertas` cambia las dos variables en el navegador, sin tocar la web.
     Ocho capturas: dos acentos, dos anchos, claro y oscuro.
  5. 🛑 Mar elige con las ocho capturas. Sin respuesta al cerrar el día, #C2F8CB. El PR no espera: cambiar de acento son
     dos líneas.
  - **Test:** cada color de acento aparece una vez por tema en `tokens.css` y ninguna en los demás archivos; contraste
    calculado de las dos parejas, de los bordes de campo y de las barras (≥ 4,5 en texto, ≥ 3 en lo demás); radios solo de
    token; una sola sombra y solo en lo que flota. Se adaptan `test_f6_rediseno.py`, `test_s7_t36_ajustes.py`,
    `test_f7_ajustes.py` y `test_f8_c_pantallas.py`.
  - Auditoría (23-dic): la primera pasada no dejó tipos de fallo que no estuvieran en `main`; `auditoria.js`, corregido.
  - Colores (23-dic, D-404; RF-21.1 y 21.2): un solo verde, fondos y zonas nuevos e iconos de la app. La muestra del paso 4, quitada.

### N · `rediseno-menu` · 25-dic
- [x] T02 — Menú flotante y las dos direcciones nuevas de RF-21.16 que ya tienen página (RF-21.10 a 21.16).
  - «Entrevista» sale de `perfil.html` a su página, con la vista de hoy. «Envío automático» llega en T04.
  - **Test:** cinco destinos, en orden, con `aria-current`; `/perfil/entrevista` redirige; a 320 y 390 px caben los cinco
    sin desplazamiento; con foco en el último botón de cada pantalla, la barra no lo tapa; el tema se dice y se guarda; el
    número de Candidaturas se lee. Se adaptan los tests de `PESTANAS` y de la cabecera (`test_s20_t08` a `t19`).

### P · `rediseno-perfil` · 26-dic
- [x] T03 — Perfil en tres pestañas, «Por hacer» corto y «Sube tu CV» (RF-21.17 a 21.20).
  - **Test:** tres pestañas con su dirección y el botón de atrás; con cinco tareas se ven tres, un botón de color y «Ver las
    demás (2)»; ninguna etiqueta interna a la vista; el aviso de RF-15.20, completo y antes del botón; `/perfil/por-hacer`
    redirige.

### C · `rediseno-cuenta` · 27 y 28-dic
- [x] T04 — Cuenta en dos bloques y página «Envío automático» (RF-21.21 a 21.24).
  - **Test:** todo lo que hoy se puede cambiar en Cuenta se puede cambiar en uno de los dos sitios (lista cerrada en el
    test); un solo interruptor del envío en toda la web; la ventana de activación, con los textos del servidor sin cambios;
    apagar «Guardar para otros envíos» sigue borrando; `/cuenta#ajustes-envio` lleva a la página nueva.

### O · `rediseno-ofertas` · 28 y 29-dic
- [x] T05 — La fila de arriba, los chips, el panel «Filtros» y la tarjeta (RF-21.25 a 21.28).
  - **Test:** los seis apartados del panel tienen todos los grupos de hoy, con «Jornada» y «Solo las que lo dicen», y
    guardar manda lo mismo que antes; la vista guardada en el navegador con un estado que ya no existe («propias»,
    «publico») cae en «Nuevas» con su filtro puesto; la tarjeta sin sueldo ni fecha no deja hueco; lo de RF-21.28, siempre
    a la vista; la pregunta del envío (S8) sale solo con el envío activo; las mismas peticiones que hoy al abrir
    (`ofertas_peticiones.js`).
- [x] T06 — El detalle y «Añadir oferta» (RF-21.29 a 21.32).
  - **Test:** un solo botón de color por estado de uso (con margen, sin él, sin plan); «Te falta o no consta» junta los tres
    orígenes sin repetir y no sale vacía; un motivo negativo no queda bajo un título que diga lo contrario; las cuatro
    acciones de «Más» funcionan con teclado; el aviso del servicio externo, antes del botón.

### E · `rediseno-entrevista` · 30 y 31-dic
- [x] T07 — La conversación (RF-21.33 a 21.39).
  - **Test:** en los cuatro estados (sin empezar, preparando, en curso y hecha); el aviso de datos, entero y antes de la
    primera caja; al enviar, la respuesta se pliega y el foco va a la pregunta nueva, anunciada; si falla la carga o el
    guardado, mensaje, «Reintentar» y lo escrito sigue ahí; el aviso de la nube sale antes del primer uso; el contador, solo
    cerca de 5.000. Con `tests/dictado_navegador.js`.

### D · `rediseno-candidaturas` · 31-dic y 1-ene
- [x] T08 — Una sola lista, con «Te toca a ti» primero (RF-21.40 a 21.43).
  - **Test:** cada estado de RF-10.7 cae en un solo chip y ninguno se pierde; los pendientes de RF-11.10 salen en «Te toca»;
    «Parar todo» a la vista con el envío activo y durante una tanda; «Prueba: no sale…» en la línea y en cada envío; el
    ejemplo, solo sin candidaturas. Sustituye los tests del tablero (`test_f3_t18_t20_pantallas.py`).

### W · `rediseno-portada` · 1 y 2-ene
- [x] T09 — La portada (RF-21.44 a 21.47), con «Avísame» apagado.
  - El apartado «Precios» (RF-21.47) ya viene de T11: aquí solo se recoloca.
  - Las imágenes salen de los datos de la demo (T15), no de `capturas_datos.py`, que usa ofertas del catálogo real.
    Se regeneran con `node tests/demo.js && node tests/portada_imagenes.js`. Se fusiona cuando Mar vea la portada.
  - **Test:** la línea «Al entrar aceptas…» acompaña a cada botón de entrar; cada imagen, con texto alternativo y medidas;
    los precios, con IVA y «Todavía no se vende»; ni «Envíala por mí» ni nada que Horma no haga; sin recursos de fuera.

### A · «Avísame»
- [x] T10 — `avisame-servidor` · 30-dic a 2-ene · carril B (recomendado). Migración 0072, rutas, confirmación, alta, baja,
  borrado por plazo, topes, contador y la excepción de RT-20 (RF-21.48 y 21.49, 21.51 a 21.53, 21.55 a 21.57). Matiza RT-20
  en `system.md`.
  - **Test:** apagado, 404; pedir no deja la dirección en ninguna tabla ni en el registro; enlace caducado, manipulado o de
    otro uso, rechazado; confirmar dos veces, una fila; la baja borra y responde igual si no estaba; rebote o queja borran;
    a los 6 meses y un día no queda; los tres topes; otro origen, rechazado; en modo prueba salen estos dos correos y
    ningún otro; subir y bajar la migración.
- [x] T11 — `avisame` · 2 y 3-ene. Formulario, página del enlace, números en Costes, política y proveedores (RF-21.49, 21.50,
  21.52, 21.53, 21.58 y 21.59).
  - **Rutas (hechas en T10):** `GET /api/avisame` → `{texto, version}` del consentimiento (404: sin botón);
    `POST /api/avisame/clic` `{plan}`; `POST /api/avisame` `{correo, plan, consentimiento: true}`;
    `POST /api/avisame/confirmar` `{token}`; `POST /api/avisame/baja` `{token}`. `plan` es `pase` o `paquete`; las que
    responden texto, en `mensaje` (errores, en `detail`).
  - **Enlaces:** `/aviso#confirmar=<token>` y `/aviso#borrar=<token>`. La página de borrarse abre también con
    `HORMA_AVISAME` apagado (RF-21.48).
  - 🛑 Antes de encender: Mar aprueba los textos (aclaraciones, M2), la política nueva está publicada y SES ha pasado su
    prueba real, con las direcciones de prueba de AWS y con el correo de Mar.
  - **Test:** sin casilla no se envía; abrir el enlace no confirma ni borra; el plan elegido llega hasta la fila; el clic se
    cuenta una vez por carga; el foco va al mensaje de resultado; el consentimiento enseñado es el de la versión guardada.
- [ ] T12 — `avisame-venta` · antes de abrir la venta (019). «Avisar a quien lo pidió» en Costes (RF-21.54). No bloquea la
  puerta de este paso.
  - **Test:** con el cobro apagado, no se puede; dos pulsaciones a la vez, un correo por persona; un corte a medias no repite;
    al salir, la fila se borra y los números quedan.

### X · Demo pública · carril B
- [x] T15 — `demo` · 28 y 29-dic. El comando, los datos inventados y su comprobación (RF-21.64 a 21.69, con 21.68b; las capturas de `capturas.js`, también con la
  responsable inventada). Comprobar dónde está
  alojado el portfolio y si admite otra dirección sin pagar (S23).
  - **Test:** la comprobación falla con un correo que no acabe en `.test`, una clave, `hormajobs.com`, otro valor en el bloque legal, otro NIF o NIE
    con formato válido o una petición sin grabar, puestos a propósito; todas las pantallas de RF-21.69 cargan sin servidor; los campos, desactivados; el aviso, en todas; volver a
    lanzarlo da lo mismo.
  - La CI prueba la comprobación y el fichero de respuestas; el recorrido con navegador lo hace el propio comando, que
    necesita Docker y Chrome.
- [ ] T16 — `demo-final` · 3-ene, tras T13. Regenerarla con el diseño final y prepararla para el 4-ene.
  - 🛑 Mar la recorre y da permiso para publicarla en el portfolio.
- [ ] T17 — 🛑 Vídeo de 2 minutos en YouTube (Mar), grabado solo sobre la demo (RF-21.68b), con un guion corto que se le da hecho.

### R · `rediseno-repaso` · 3-ene
- [ ] T13 — Repaso final (RF-21.8, 21.61 a 21.63).
  - Nota (27-dic): acento sin bordes y logo, en `rediseno-acento` (#58). En `rediseno-repaso`, los puntos 1 a 3 y el aire entre un botón y el panel que le sigue (Candidatura).
  - Iconos (27-dic, D-420; RF-21.1b): la H cian sobre fondo claro en todos, en SVG, con versión e icono de iPhone.
  - 28-dic: hechos los puntos 1 a 3, el aire entre botón y panel, el logo y nombre (D-423), los avisos del perfil (D-425),
    capturas y auditoría de todas las pantallas sin fallos. Faltan: solo teclado y ampliación al 200 %; mirar a 390 px y
    Admin las capturas que no se han revisado a ojo; las notas de Mar del 29 y sus capturas.
  - 28-dic: RF-21.6 en todas las pantallas de usuario (S50); la auditoría cuenta los botones de color.
  - D-432 (28-dic), pendiente. Primero cambian RF-21.18 y RF-21.21, con «Aún vacío»; sin color nuevo ni funciones menos.
    - Portada: logo y nombre alineados con el borde izquierdo del texto, también a 390 px.
    - «Por hacer»: una línea por tarea, con «Dar por visto» y su botón a la derecha; «Ver las demás (N)» arriba a la
      derecha; a 390 px, los botones debajo, sin aire de más. Siguen tres tareas y un botón de color.
    - «Tus datos»: una línea por cosa, sin tarjetas dentro de la tarjeta; lo que tiene contenido se despliega como hoy;
      lo vacío, junto en «Aún vacío», y cada nombre abre su «Añadir». Se conserva «Salen arriba en tus CV y cartas. La
      IA no los ve».
    - Cuenta: nombre y correo (de lo ya guardado; sin nombre, solo el correo) con «entras con Google» y «Salir»; envío
      automático con su estado y «Tengo un código»; permisos, descargar y borrar; enlaces legales en una fila al final.
      Sitio para «Tus compras» y el correo de ofertas (RF-21.21).
    - Candidatura: «Ver oferta original» y el «Editar» de la carta no tocan el panel de debajo.
    - Capturas en claro: portada, Perfil y Cuenta (1280 y 390) y Ofertas y Candidatura (1280), en
      `Extra Horma jobs\repaso-t13-28dic\finales`.
  - Después de D-432: solo teclado, ampliación al 200 %, y Admin y 390 px a ojo.
  1. Textos, frase a frase y no solo por palabras: `textos.js`, `comun.js`, los HTML, los avisos del servidor y los correos.
     Ya vistos: «Autónoma o freelance» (`comun.js` y `tools/evaluar_condiciones.py`) y «de alta como autónoma»
     (`textos.js`, `cuentaPropia`). Los puestos sugeridos no se tocan.
  2. Todas las pantallas, Admin incluido: capturas, auditoría, solo teclado y ampliación al 200 %.
  3. Buscar estilos, textos y funciones sin uso, y borrarlos. `AGENTS.md` y la guía de la 006, al día.
  - **Test:** los textos ya vistos, corregidos; ninguna clase de `estilo.css` sin uso; auditoría sin fallos.

### Puerta
- [ ] T14 — 🛑 Puerta del paso 13: un solo lote de Mar en el servidor, unos 30 minutos, en el ordenador y en su móvil: el
  recorrido entero (entrar, filtrar, abrir una oferta, preparar, revisar, responder una pregunta dictando, mirar el
  envío, Cuenta) y «Avísame» con su correo (pedir, confirmar, borrarse).
  - Cubre también lo que quedaba de 016 T16 y 020 T21 (D-405): móvil y dictado; 390 y 1280 px, en claro y en oscuro.

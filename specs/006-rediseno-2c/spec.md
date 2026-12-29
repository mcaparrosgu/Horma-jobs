---
type: spec
title: rediseno-2c — Spec funcional
description: Requisitos del rediseño visual «Editorial» (dirección 2c) de todas las pantallas de Horma, en notación EARS. Incluye la guía de tokens y componentes que deben seguir las pantallas nuevas, y las reglas de accesibilidad.
tags: [spec, frontend, diseno, accesibilidad, tokens, componentes]
status: active
sources: [./clarifications.md, ../system.md, ../constitution.md, ../002-perfil-recomendacion/spec.md, ../003-candidatura/spec.md, ../005-correcciones-profesor/spec.md]
generated: { at: 2026-11-19 }
verified: { by: human, at: 2026-11-19 }
stale_after: null
---

# rediseno-2c — Especificación

## Contexto
Horma cambia de aspecto. Sale el marco Passe-Partout, provisional, y entra la dirección 2c
«Editorial» en todas las pantallas:
- fondo hueso y tinta negra;
- lima como único color de marca;
- todo recto, sin radios ni sombras;
- titulares grandes en Familjen Grotesk y etiquetas en DM Mono, en mayúsculas.

**No cambia lo que hace cada pantalla:** mismos datos, mismas acciones, mismas reglas (RF-5.2 sigue
vigente: sin «Condiciones»). Esta spec es además la **guía de diseño** que deben seguir las pantallas
que se creen después (RF-6.9).

Los requisitos transversales (RT-xx) están en [system.md](../system.md) y las respuestas del Clarify,
en [clarifications.md](./clarifications.md); aquí se citan como P1…P3.

## Requisitos (EARS)

### Tokens y temas (RF-6.1)
- **RF-6.1** Todos los valores de diseño (colores, fuentes, tamaños, grosores, espaciados) DEBERÁN
  vivir en **un único archivo de tokens**. Fuera de él NO DEBERÁ haber colores escritos a mano, ni
  radios, sombras ni familias tipográficas (P3; radios y sombra, RF-21.3 y 21.4).
- **RF-6.1b y 6.1c** *(Sustituidos por la spec 021, RF-21.1 y 21.2: un solo verde, fondos, zonas y texto.)* Los valores,
  en `horma/web/static/tokens.css`.
- **RF-6.1d** El tema oscuro DEBERÁ aplicarse cuando el sistema lo prefiera. CUANDO la usuaria
  elija un tema con el botón de la cabecera, su elección DEBERÁ mandar sobre la del sistema y
  recordarse en ese navegador. SI el navegador no permite guardarla, la página DEBERÁ funcionar igual
  con el tema del sistema.

### Tipografía (RF-6.2)
- **RF-6.2** Titulares, texto y etiquetas en **Familjen Grotesk** (400-700). **DM Mono** (400-500) queda para cifras y
  Admin (RF-21.5).
- **RF-6.2b** Las fuentes DEBERÁN servirse desde la propia Horma, sin pedir nada a terceros (la CSP no
  se relaja). SI no cargan, DEBERÁ verse la fuente del sistema.
- **RF-6.2c** *(Cambiado por la spec 021, RF-21.5.)* Escala tipográfica:

  | Elemento | Tamaño | Otros |
  |---|---|---|
  | texto base | 16 px | interlineado 1,4-1,5 |
  | h1 de pantalla | 36 px (móvil 28 px) | peso 600, tracking −0,02 em, interlineado 1,05 |
  | título de elemento de lista | 21 px | peso 600, tracking −0,02 em |
  | nota de compatibilidad | 28 px | DM Mono, peso 500 |
  | etiqueta | 13 px | texto del cuerpo, peso 600, apagado, sin mayúsculas |
  | entradilla bajo el h1 | 17 px | apagado, máx. 62 caracteres de ancho |
  | pregunta de la entrevista *(añadida por la spec 020, RF-20.1)* | 21 px | texto del cuerpo, peso 600, interlineado 1,3, sin tracking negativo, tinta, máx. 62 caracteres de ancho |

  *(Añadido por la spec 020, RF-20.2.)* El estilo de etiqueta, solo para etiquetas de hasta cuatro palabras
  (de campo, de cabecera de tabla y de título de bloque). Preguntas, frases y textos de casillas, en el texto del cuerpo.

### Cabecera y navegación (RF-6.3)
- **RF-6.3** *(Spec 021: para el usuario, lo sustituye el menú flotante, RF-21.10 a 21.13, al construirse su bloque N.)* Todas las pantallas con sesión DEBERÁN llevar la misma cabecera, generada en un solo
  sitio:
  - **Marca:** el logo de Horma (la H) y «Horma», a los tamaños de RF-21.1b (spec 021), que enlaza a Ofertas (RF-10.1d).
  - **Navegación:** «Principal», con las pestañas de RF-10.1c (spec 010):
    - cada una mide al menos 44 px de alto;
    - la activa lleva `aria-current="page"`, fondo lima, texto tinta y peso 700;
    - el resto va en apagado y pasa a tinta al pasar el ratón.
  - **A la derecha:** *(spec 020: para la usuaria, lo sustituye RF-20.26 al construirse su bloque C; admin, igual)* el nombre del perfil con su inicial en un círculo de 32 px, el botón de tema
    y «Salir».
  - SI el perfil no tiene nombre, no se muestran ni el nombre ni la inicial.
  - NUNCA DEBERÁ mostrarse una foto.
  - Las pantallas de admin DEBERÁN llevar la misma marca, tema y «Salir», sin las pestañas de usuaria. Sus
    enlaces entre ellas, en RF-8.2b (spec 008).
- **RF-6.3b** — Sustituido por RF-10.1c (spec 010), que deja sin efecto P2. El aspecto de las pestañas sigue en RF-6.3.
- **RF-6.3c** *(Spec 021: lo sustituye RF-21.12 al construirse su bloque N.)* *(Spec 020: dos filas, RF-20.27, al construirse su bloque C.)* En móvil (< 900 px), la navegación DEBERÁ ir en una **barra superior**, bajo la marca y fija al
  desplazarse:
  - las pestañas, en una sola fila con línea superior; si no caben, la fila se desplaza de lado y la activa
    queda centrada;
  - pestañas de al menos 48 px de alto y texto de 14 px, sin cortar palabras;
  - la activa, en lima.
- **RF-6.3d** — Sustituido por RF-8.2b (spec 008). La regla de la cabecera de admin sigue en RF-6.3.
- **RF-6.3e** — Sustituido por RF-10.1 (spec 010).

### Componentes (RF-6.4) — guía para cualquier pantalla
Cada pantalla DEBERÁ construirse con estos componentes. Una pantalla nueva NO DEBERÁ inventar otros
mientras uno de estos sirva (RF-6.9).

| Componente | Cómo es |
|---|---|
| **Título de pantalla** | h1 editorial (RF-6.2c) y entradilla en apagado |
| **Botón primario** | 44 px de alto mínimo, fondo de acento, texto sobre-acento, sin borde, peso 700, radio de 12 px; hover `brightness(1.05)`. Uno por vista como mucho (RF-21.6) |
| **Botón secundario** | fondo superficie-2, sin borde, radio de 12 px, texto tinta; hover, algo más oscuro |
| **Botón de texto** | subrayado con desplazamiento de 4 px, peso 600, 44 px de alto |
| **Campo** | 44 px de alto, fondo superficie-2, sin borde, radio de 8 px; en móvil, texto de 16 px (para que iOS no haga zoom). La etiqueta va encima, en estilo de etiqueta |
| **Cuadro de texto** (añadido por la spec 011) | campo de varias líneas con el ancho de su columna: crece en alto con lo que se escribe (hasta el 70 % de la pantalla; después se desplaza por dentro), nunca en ancho, y solo se estira en vertical (`resize: vertical`, `contain: inline-size`). Mismo fondo que el campo |
| **Casilla** | 22 px, la del navegador, con la fila entera clicable de 44 px; marcada, en el acento; sin marcar, con su contorno gris (spec 021, RF-21.2) |
| **Grupo de casillas** | zona como un panel, con su título **dentro** de la zona, nunca a caballo del canto |
| **Panel** | superficie, sin borde, sombra leve en claro, radio de 12 px, 20 px de relleno (16 px en móvil). Agrupa formularios y filtros |
| **Panel desplegado** | superficie, sin borde y con la sombra leve. Para guías y detalles |
| **Lista editorial** | filas sin caja ni línea, separadas por 26 px de relleno vertical |
| **Fila desplegable** | toda la fila es clicable, con un chevrón de 44 px dibujado con bordes que lleva `aria-expanded` y `aria-controls`; el contenido desplegado va debajo, separado por espacio. Los clics en los enlaces y botones de dentro no la pliegan |
| **Plegable** | `<details>`/`<summary>` o botón con `aria-expanded`, con el mismo chevrón |
| **Línea** (spec 021, RF-21.18b y 21.21) | `.linea`: el texto a la izquierda (lo que es en 600; su valor, en gris) y, a la derecha, un enlace de texto o un botón secundario; 44 px de alto como mínimo, sin tarjetas dentro de la tarjeta. Lo vacío se junta en una fila («Aún vacío») y los enlaces legales van en otra, al pie |
| **Pestañas de vista** (spec 021, RF-21.17) | `<nav>` con un enlace en píldora de 44 px por vista, cada uno con su dirección; el activo lleva `aria-current="page"`, relleno de acento y peso 700. Un contador a 0 no se ve y cada contador se lee con su palabra |
| **De dónde sale cada línea** (añadido por la spec 017) | panel propio, fuera de los documentos, con un plegable «Ver las citas» cerrado de entrada; dentro, por documento (etiqueta en mono), una lista con la línea en tinta y debajo cada cita de la fuente en `blockquote` |
| **Menú flotante** (spec 021, RF-21.10 a 21.15) | cinco destinos con icono y nombre: desde 900 px, a la izquierda, con la marca arriba y el tema abajo; por debajo, barra flotante abajo. El activo, en acento y peso 700 |
| **Conversación** (spec 021, RF-21.9) | turnos en burbujas sin borde: la pregunta a la izquierda, en superficie; la respuesta a la derecha, en superficie-2, con «Editar» y «Borrar» como enlaces de texto |
| **Chips** (spec 021, RF-21.25) | botones en píldora de 44 px; el elegido lleva `aria-pressed`, relleno de acento y peso 700. Un filtro puesto es una píldora con su «Quitar» |
| **Panel lateral** (spec 021, RF-21.26) | `<dialog>` pegado a la derecha, de 32 rem como mucho (a pantalla completa en el móvil), con la cabecera y «Cerrar» fijos y las secciones plegables con su contador |
| **Tarjeta de oferta** (spec 021, RF-21.27) | fondo de superficie, sombra leve y radio de panel, con el chevrón arriba a la derecha y el detalle plegado debajo |
| **Barra de compatibilidad** | 6 px de alto, en píldora, pista y relleno según el tema (el dato va además en cifra); `role="meter"` con valor, mínimo y máximo. A su lado, la nota en DM Mono |
| **Línea de compatibilidad** (añadida por la spec 012) | una frase corta bajo la barra, en texto de 14 px y color apagado, alineada con la barra; dice qué pasa sin depender del color («Pide menos de lo que tienes»). No cambia la nota. La primera es el veredicto («Muy compatible»), en tinta y peso 600; debajo van las condiciones que faltan, unidas con « · ». Con nota de la usuaria, la barra y el número son los suyos y se añade, al final, «Mi valoración: 40 · Horma: 75» y su motivo. Orden: veredicto, condiciones que faltan, «Pide menos de lo que tienes», la valoración y el motivo |
| **Ayuda «?»** | botón de 44 × 44 px con un círculo de 20 px; abre una ayuda propia con foco o clic (no basta con `title`) y lleva `aria-label` «Qué significa …», `aria-expanded` y `aria-describedby`. Se cierra con Esc (el foco vuelve al «?»), con un clic fuera o al perder el foco |
| **Explicación plegable** | la ayuda «?» junto al título de un bloque, con la explicación del bloque dentro (`montarExplicaciones()` en `comun.js`, sobre un párrafo marcado con `data-explicacion`). Sustituye a los párrafos explicativos sueltos (RF-10.14m) |
| **Respuesta con dictado** (añadida por la spec 016) | cuadro de texto (el de la spec 011) con, debajo, un botón secundario de 44 px con el icono de un micrófono (`aria-label` «Dictar»); mientras dicta, «Descartar», unas barras que se mueven cuando oye, el tiempo, el botón primario de enviar y el estado dicho con texto («Te estamos oyendo» o «Escuchando… habla cuando quieras»); sin movimiento si el sistema pide reducirlo y el contador «n de 5000». Si el navegador pide aviso o descarga, un panel con sus botones; sin reconocimiento de voz, no hay botón y la ayuda lo dice. Utilizable con teclado |
| **Respuesta sugerida** (añadida por la spec 016) | bajo la pregunta en curso, el botón secundario «Ver respuesta sugerida» de 44 px (en la entrevista como vista, el botón de texto «Ver una orientación», RF-20.18); mientras escribe, una frase con `role="status"`. La sugerencia va en un panel con el título «Una orientación, no tu respuesta», el texto y la línea «Escríbela con tus palabras…». Cada hueco va entre corchetes, subrayado y en peso 600: se distingue sin color. Sin botón de copiar |
| **Aviso** | texto con `role="status"` (o `alert` si es un error; en su propia fila, sin flotar sobre lo de debajo, RF-21.7), con el color de error y nunca solo con color: el texto dice qué pasó |
| **Tabla de datos** (admin) | cabeceras mono, filas sin línea, desplazamiento horizontal dentro de su caja en móvil |
| **Documento** (CV y carta) | hoja de superficie con sombra leve, tipografía del cuerpo y anchura de lectura |
| **Ventana** (añadida por la spec 008) | `<dialog class="ventana">` modal de ancho de lectura (60 rem como máximo), sin borde, radio de 20 px y sombra, cabecera con el título y «Cerrar» (secundario de 44 px), cuerpo con desplazamiento propio; con un documento (CV o carta), el documento ocupa todo el cuerpo (spec 011, T08o). Esc la cierra y el foco vuelve al botón que la abrió. Generaliza el visor de CV de Perfil |
| **Barra de avance** (añadida por la spec 008) | pista de 6 px sin radio ni borde con relleno según el tema, `role="progressbar"` con `aria-valuenow`, mínimo y máximo, y encima una frase en mono con el porcentaje («Calculando la compatibilidad de las ofertas · 40 %»). Entre pasos avanza sola según lo que suele tardar la tarea, rápida al principio y cada vez más despacio, hacia el 95 %; si el % no cambia en 3 s, el relleno late; al volver de otra pestaña cuenta el tiempo fuera (RF-10.8c, D-035). El color nunca es la única señal. Sin animación si se pide reducir el movimiento |
| **Aviso con dos acciones** (añadido por la spec 009) | fila con el texto a la izquierda y dos botones a la derecha, ambos de 44 px de alto. En móvil, el texto arriba y los botones debajo. Lleva el texto del aviso, nunca solo un color |
| **Tarea de «Por hacer»** (spec 020, RF-20.11) | una frase, un solo botón (de color solo el de la primera) y, como enlaces de texto, «Dar por visto» e «Ideas para medirlo» |
| **Motivo junto al dato** (spec 020, RF-20.12) | zona en superficie-2 encima del dato al que se llega desde «Por hacer», con el foco; se quita al guardar o al cambiar de pestaña |
| **Aviso con elección de longitud** (añadido por la spec 009) | el aviso con dos acciones con el texto arriba y las dos opciones debajo, de igual ancho («Mantener la longitud» y «Que Horma lo sintetice») |
| **Lectores de «Cómo lo leerán»** (añadido por la spec 013) | dentro de un panel, una fila por lector: etiqueta en mono, una frase en tinta y peso 600 (en color de error si algo falla, con el texto diciendo qué) y debajo, si las hay, las mejoras en lista y «Leído antes de tus cambios» en apagado. Desde 901 px, la etiqueta a la izquierda (14 rem) y el texto a la derecha; en móvil, apiladas. Sin las palabras de RF-6.8 |
| **Ideas para medirlo** (añadido por la spec 013) | enlace de texto en una tarea de «Por hacer» o en el motivo junto al dato, que abre debajo dos listas de preguntas con su título («Para cualquier puesto» al momento, «Para este puesto» cuando llegan) y una línea apagada que dice que son solo preguntas y no entran en el CV. Se cierra con el mismo enlace |
| **Editor con formato** (añadido por la spec 013) | hoja editable sobre superficie-2 (tipografía del cuerpo, anchura de lectura), foco visible, `role="textbox"` con `aria-multiline` y `aria-label`; encima, para el CV, una fila de botones secundarios de 44 px («Negrita», «Lista», «Título»). La carta no lleva barra: solo párrafos. Lo pegado entra sin formato. Por dentro guarda el mismo Markdown |
| **Selector de diseño** (añadido por la spec 013) | campo de selección de 44 px con su etiqueta encima («Diseño del PDF», en mono), de ancho máximo 24 rem, y debajo una línea apagada que describe el diseño elegido. Va junto a «Aprobar y descargar», a «Descargar CV/carta» y a «Descargar PDF» de Perfil, y Horma recuerda el último |
| **Indicador de avance** (añadido por la spec 010) | Retirado: la cabecera no muestra ningún indicador; el avance se ve solo en la pantalla de la tarea, con la barra de avance (RF-10.8, spec 010) |
| **Barra de rango** (añadida por la spec 011) | un solo control para un mínimo y un máximo: pista de 6 px sin borde, tramo elegido en el color de relleno, dos tiradores con zona táctil de 44 px y sus dos números en mono a los lados. El mínimo no pasa del máximo. Se maneja con el teclado (flechas) y cada tirador lleva su `aria-label`. Etiqueta encima, como un campo |
| **Botón de archivo** (añadido por la spec 011) | sigue la norma de los botones: primario si subir el archivo es la acción principal de la pantalla («Subir mi CV» en Ofertas, «Elegir archivos» en Perfil sin CV) y secundario si no («Subir archivos» en Perfil con CV) |

Al pintar cualquier componente:
- el texto se pone con `textContent` (o `nodo()` de `comun.js`), nunca con `innerHTML`;
- lo que cambia de tamaño (el relleno de las barras) se fija desde el JS (`el.style.width`), nunca con `style=`
  en el HTML, que la CSP no admite;
- lo que la pantalla recuerda en el navegador (tema, vista) va en `localStorage` dentro de `try/catch`; sin él,
  la pantalla funciona con sus valores por defecto;
- escritorio y móvil comparten un solo DOM: la tabla pasa a tarjetas solo con CSS.
- los textos visibles viven solo en `textos.js`: la API devuelve un código y la pantalla pone el texto.
  `textos.js` se carga antes que `comun.js` en todas las páginas, también en las de admin (spec 010, S1);
- una pantalla que espera a una tarea la sigue con `seguirTarea()` de `comun.js`, sin sondeos propios (S3). La
  barra de avance se crea al empezar y se conserva su nodo: no se rehace al repintar (S10);
- las fechas se guardan como AAAA-MM y se pintan como MM-AAAA (S8);
- dentro de un `.panel`, el `h2` va sin margen superior; en una columna, un solo estilo de tarjeta; sin columnas
  huérfanas ni botones estirados (S7; ver RF-6.4b).

- **RF-6.4b** Simetría (prioridad alta de Mar): los elementos de una misma fila o rejilla DEBERÁN
  tener la misma altura, la misma separación y estar alineados por abajo. Una etiqueta o un contador
  NO DEBERÁN descolocar a sus vecinos. Los contadores y las marcas dentro de un control ocupan un
  tamaño fijo y se colocan siempre en el mismo sitio. Se comprueba a 1280 y 390 px antes de dar una
  pantalla por buena.

### Ofertas (RF-6.5), antes «Recomendadas»
Ofertas (`/ofertas`) es la antigua Recomendadas con otro nombre (RF-10.6, spec 010).
- **RF-6.5** Orden de la pantalla:
  1. h1 «Ofertas» y entradilla: «Ofertas ya revisadas, sin fraudes ni
     ofertas fantasma, para tu perfil». Si hay titular, va detrás de dos puntos.
  2. La fila de buscar, «Filtros», orden y «Añadir oferta», y los chips: RF-21.25 y 21.26 (spec 021).
  3. Contador «N ofertas» (con «· M sin compatibilidad en total» si las hay) con `aria-live` y el plegable
     «Cómo leer las recomendaciones».
  4. La lista.
- **RF-6.5b y RF-6.5c** — Sustituidos por la spec 021 (RF-21.25 y 21.27): la tabla pasa a tarjetas.
- **RF-6.5d** Al desplegar una tarjeta DEBERÁ verse el detalle de RF-21.29 a 21.31 (spec 021): a la izquierda, el porqué,
  en un máximo de 64 caracteres de ancho, con la corrección enviada y los avisos de nota desfasada o explicación retirada;
  a la derecha, la acción de color, «Ver oferta original» y «Más».

### Resto de pantallas (RF-6.6)
Mismo contenido y mismas acciones, con los componentes de RF-6.4:

| Pantalla | Cómo queda |
|---|---|
| Landing (`/`, sin sesión) | Contenido: RF-8.1b y RF-10.1. Cabecera con la marca, el tema y «Continuar con Google»; «Qué hace Horma» como lista editorial y «Cómo empezar» como lista numerada |
| Perfil | Contenido y orden: RF-10.5b (spec 010); por vistas, RF-20.6 a RF-20.16 (spec 020). Secciones del perfil con etiquetas mono y la descripción con ejemplos (RF-5.1c). Los documentos se ven en una ventana (RF-6.4) |
| Candidaturas | h1 «Candidaturas». Tablero con una columna por estado visible (RF-10.7), cabeceras mono con su contador, las candidaturas como filas con línea y «Cerrada» plegada; en móvil, las columnas se apilan |
| Candidatura | h1 con el puesto y la empresa debajo en apagado. «Revisa esto» en un panel. Documentos CV y carta (RF-6.4). «Detalles» plegado. «Aprobar y descargar» como único primario. Cambios de estado como secundarios. Historial como lista |
| Admin: Ingesta, Catálogo, Costes y Envíos | Cabecera de admin (RF-6.3). Tablas de datos (RF-6.4), editor JSON como campo de texto mono, y estados con texto |
| Sin conexión | Marca, h1 «Sin conexión» y texto en apagado, solo con estilos precargados |

Preferencias pasó a «Qué buscas» (RF-8.4b), el CV base salió (RF-10.3e) y Añadir oferta es una ventana de
Ofertas (RF-10.6b).

### Accesibilidad (RF-6.7)
- **RF-6.7** Todo texto DEBERÁ tener un contraste de al menos 4,5:1 (3:1 para el texto grande), en claro y en
  oscuro. Los controles no llevan borde (RF-21.2): se reconocen por su relleno y su texto.
- **RF-6.7b** Todo objetivo táctil DEBERÁ medir al menos 44 × 44 px, incluidas las ayudas «?» y los
  chevrones.
- **RF-6.7c** El foco DEBERÁ verse siempre: contorno de 3 px en el color del texto, separado 2 px.
- **RF-6.7d** — Sustituido por RF-21.2 (spec 021).
- **RF-6.7e** El color NUNCA DEBERÁ ser la única señal: los puestos, las notas, los estados y los
  avisos siempre llevan texto.
- **RF-6.7f** CUANDO el sistema pida reducir el movimiento, los giros de chevrón y los despliegues
  NO DEBERÁN animarse.
- **RF-6.7g** Sin desplazamiento horizontal de la página a 390 px; solo dentro de las tablas de admin.

### Textos (RF-6.8)
- **RF-6.8** Ningún texto visible DEBERÁ decir «match», «ATS» ni «trazabilidad». En su lugar:
  «compatibilidad», «formato legible por los filtros de las empresas» y «de dónde sale».
- **RF-6.8b** Nunca se muestran la edad, una foto, la nacionalidad ni datos de salud (constitución).

### Pantallas nuevas (RF-6.9)
- **RF-6.9** Toda pantalla que se cree después DEBERÁ:
  - enlazar los tokens y la hoja común;
  - usar la cabecera común (RF-6.3);
  - construirse con los componentes de RF-6.4;
  - cumplir RF-6.7 y RF-6.8.

  SI necesita un componente nuevo, DEBERÁ añadirse primero a esta guía. `AGENTS.md` DEBERÁ recoger
  esta regla.

### PWA (RF-6.10)
- **RF-6.10** El color de tema y el fondo de la PWA (manifiesto y `theme-color`) DEBERÁN ser los de
  2c. Además, la página «Sin conexión» DEBERÁ verse con la paleta 2c sin red.

## Criterios de aceptación (puerta de salida)
- [x] Ninguna página lleva el marco Passe-Partout, y todas enlazan los tokens.
- [x] Un test comprueba que no hay colores hex fuera del archivo de tokens.
- [x] Ningún HTML lleva estilos ni scripts en línea, y la CSP no cambia.
- [x] Las 11 pantallas, vistas a 1280 px y 390 px, en claro y en oscuro:
  - [x] sin desplazamiento horizontal;
  - [x] cabecera común;
  - [x] menú superior en móvil.
- [x] Recomendadas:
  - [x] cumple RF-6.5 a RF-6.5f frente al diseño 2c;
  - [x] sin «Condiciones»;
  - [x] la primera fila sale desplegada;
  - [x] «Corregir explicación» y «Preparar candidatura» funcionan como antes.
- [x] Auditoría sin fallos de contraste, nombre accesible ni tamaño de objetivo, en Recomendadas, Perfil y
      Candidatura, con los dos temas.
- [x] Revisión de usabilidad de las 11 pantallas hecha (T17b). Cada hallazgo está corregido o
      tiene la decisión de Mar.
- [x] El botón de tema cambia y recuerda el tema; sin almacenamiento, sigue al sistema.
- [x] Ningún texto visible con «match», «ATS» o «trazabilidad» (test).
- [x] Toda la batería de tests en verde. Los textos y los ids que fijaban los tests se conservan,
      salvo los cambios declarados aquí.
- [x] `AGENTS.md` recoge RF-6.9.

## Fuera de alcance
- Cambiar funciones, datos o flujos de cualquier pantalla.
- Logotipo nuevo y aspecto de los PDF generados.
- Un framework de frontend o un paso de compilación del CSS.

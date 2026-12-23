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
- **RF-6.1b** *(Cambiado por la spec 021, RF-21.1 y 21.2.)* El acento sale de `--accent` (relleno) y `--accent-strong`
  (líneas, foco, enlaces y barras); ningún otro token repite su valor. Paleta clara (por defecto):

  | Token | Valor | Uso |
  |---|---|---|
  | fondo | `#f6f6f2` | página |
  | superficie | `#ffffff` | campos, paneles desplegados |
  | superficie-2 | `#ecece6` | hover de secundarios |
  | tinta | `#0a0a0a` | texto |
  | apagado | `#55554f` | texto secundario, etiquetas |
  | línea | `#d9d9d2` | bordes de panel y separadores |
  | borde de campo | `#86867f` | campos y botones secundarios (3:1) |
  | acento | `#c2f8cb` | relleno de primarios y pestaña activa |
  | acento fuerte | `#1f7a3a` | enlaces, foco, líneas y relleno de barra |
  | pista de barra | `#dcdcd5` | fondo de barras; el relleno se separa de ella 3:1 |
  | error | `#a3201a` | avisos de error |

- **RF-6.1c** *(Cambiado por la spec 021.)* Paleta oscura: fondo `#0a0a0a`, superficie `#161616`, superficie-2 `#1d1d1d`,
  tinta `#f6f6f2`, apagado `#a9a9a2`, línea `#2c2c2a`, borde de campo `#6a6a64`, pista de barra `#3a3a36`. En oscuro, el
  acento fuerte es el propio acento.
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
  - **Marca:** cuadrado lima de 22 px y «Horma» en 26 px, que enlaza a Ofertas (RF-10.1d).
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
| **Botón primario** | 44 px de alto mínimo, fondo de acento, texto sobre-acento, borde de 1 px en acento fuerte, peso 700, radio de 12 px; hover `brightness(1.05)`. Uno por vista como mucho (RF-21.6) |
| **Botón secundario** | transparente, borde de 1 px del color de campo, radio de 12 px, texto tinta; hover en superficie-2 |
| **Botón de texto** | subrayado con desplazamiento de 4 px, peso 600, 44 px de alto |
| **Campo** | 44 px de alto, superficie, borde de 1 px que contrasta 3:1, radio de 8 px; en móvil, texto de 16 px (para que iOS no haga zoom). La etiqueta va encima, en estilo de etiqueta |
| **Cuadro de texto** (añadido por la spec 011) | campo de varias líneas con el ancho de su columna: crece en alto con lo que se escribe (hasta el 70 % de la pantalla; después se desplaza por dentro), nunca en ancho, y solo se estira en vertical (`resize: vertical`, `contain: inline-size`). Mismo borde y fondo que el campo |
| **Casilla** | 22 px, con la fila entera clicable de 44 px; color de marca: acento fuerte |
| **Panel** | transparente, borde de 1 px en línea, radio de 12 px, 20 px de relleno (16 px en móvil). Agrupa formularios y filtros |
| **Panel desplegado** | superficie y borde de 1 px en línea. Para guías y detalles |
| **Lista editorial** | filas sin caja, separadas por una línea inferior de 1 px y 26 px de relleno vertical. Sustituye a las tarjetas con sombra |
| **Fila desplegable** | toda la fila es clicable, con un chevrón de 44 px dibujado con bordes que lleva `aria-expanded` y `aria-controls`; el contenido desplegado va tras una línea superior. Los clics en los enlaces y botones de dentro no la pliegan |
| **Plegable** | `<details>`/`<summary>` o botón con `aria-expanded`, con el mismo chevrón |
| **Menú de apartados** (añadido por la spec 020) | `<nav>` con enlaces de 44 px de alto, uno por vista y cada uno con su dirección; el activo lleva `aria-current="page"`, una línea izquierda de 3 px y peso 700. A la izquierda desde 900 px; por debajo, una fila por apartado, con su contador y un chevrón, bajo la vista de entrada. Un contador a 0 no se ve y cada contador se lee con su palabra |
| **De dónde sale cada línea** (añadido por la spec 017) | panel propio, fuera de los documentos, con un plegable «Ver las citas» cerrado de entrada; dentro, por documento (etiqueta en mono), una lista con la línea en tinta y debajo cada cita de la fuente en `blockquote` |
| **Etiqueta de puesto** | 28 px de alto, borde de 1 px, fondo transparente, texto de 13 px y peso 600. El color sale del tono de la familia, con un contraste de al menos 4,5:1 en los dos temas. El texto siempre visible |
| **Barra de compatibilidad** | 6 px de alto, en píldora y sin línea de borde (el relleno contrasta 3:1 con la pista), pista y relleno según el tema; `role="meter"` con valor, mínimo y máximo. A su lado, la nota en DM Mono |
| **Línea de compatibilidad** (añadida por la spec 012) | una frase corta bajo la barra, en texto de 14 px y color apagado, alineada con la barra; dice qué pasa sin depender del color («Pide menos de lo que tienes»). No cambia la nota. La primera es el veredicto («Muy compatible»), en tinta y peso 600; debajo van las condiciones que faltan, unidas con « · ». Con nota de la usuaria, la barra y el número son los suyos y se añade, al final, «Mi valoración: 40 · Horma: 75» y su motivo. Orden: veredicto, condiciones que faltan, «Pide menos de lo que tienes», la valoración y el motivo |
| **Ayuda «?»** | botón de 44 × 44 px con un círculo de 20 px; abre una ayuda propia con foco o clic (no basta con `title`) y lleva `aria-label` «Qué significa …», `aria-expanded` y `aria-describedby`. Se cierra con Esc (el foco vuelve al «?»), con un clic fuera o al perder el foco |
| **Explicación plegable** | la ayuda «?» junto al título de un bloque, con la explicación del bloque dentro (`montarExplicaciones()` en `comun.js`, sobre un párrafo marcado con `data-explicacion`). Sustituye a los párrafos explicativos sueltos (RF-10.14m) |
| **Respuesta con dictado** (añadida por la spec 016) | cuadro de texto (el de la spec 011) con, debajo, un botón secundario de 44 px con el icono de un micrófono (`aria-label` «Dictar»); mientras dicta, «Descartar», unas barras que se mueven cuando oye, el tiempo, el botón primario de enviar y el estado dicho con texto («Te estamos oyendo» o «Escuchando… habla cuando quieras»); sin movimiento si el sistema pide reducirlo y el contador «n de 5000». Si el navegador pide aviso o descarga, un panel con sus botones; sin reconocimiento de voz, no hay botón y la ayuda lo dice. Utilizable con teclado |
| **Respuesta sugerida** (añadida por la spec 016) | bajo la pregunta en curso, el botón secundario «Ver respuesta sugerida» de 44 px (en la entrevista como vista, el botón de texto «Ver una orientación», RF-20.18); mientras escribe, una frase con `role="status"`. La sugerencia va en un panel con el título «Una orientación, no tu respuesta», el texto y la línea «Escríbela con tus palabras…». Cada hueco va entre corchetes, subrayado y en peso 600: se distingue sin color. Sin botón de copiar |
| **Aviso** | texto con `role="status"` (o `alert` si es un error; en su propia fila, sin flotar sobre lo de debajo, RF-21.7), con el color de error y nunca solo con color: el texto dice qué pasó |
| **Tabla de datos** (admin) | cabeceras mono, filas con línea inferior, desplazamiento horizontal dentro de su caja en móvil |
| **Documento** (CV y carta) | hoja de superficie con borde de 1 px en línea, tipografía del cuerpo y anchura de lectura |
| **Diferencias** | lo añadido, en tinta, con una línea izquierda de 3 px y peso 500 (`.linea-anadida`); lo quitado, tachado y en apagado (`.linea-quitada`). Nunca solo con color (RF-6.7e) |
| **Ventana** (añadida por la spec 008) | `<dialog class="ventana">` modal de ancho de lectura (60 rem como máximo), borde de 1 px en línea, radio de 20 px y sombra, cabecera con el título y «Cerrar» (secundario de 44 px), cuerpo con desplazamiento propio; con un documento (CV o carta), el documento ocupa todo el cuerpo (spec 011, T08o). Esc la cierra y el foco vuelve al botón que la abrió. Generaliza el visor de CV de Perfil |
| **Barra de avance** (añadida por la spec 008) | pista de 6 px sin radio ni borde con relleno según el tema, `role="progressbar"` con `aria-valuenow`, mínimo y máximo, y encima una frase en mono con el porcentaje («Calculando la compatibilidad de las ofertas · 40 %»). Entre pasos avanza sola según lo que suele tardar la tarea, rápida al principio y cada vez más despacio, hacia el 95 %; si el % no cambia en 3 s, el relleno late; al volver de otra pestaña cuenta el tiempo fuera (RF-10.8c, D-035). El color nunca es la única señal. Sin animación si se pide reducir el movimiento |
| **Aviso con dos acciones** (añadido por la spec 009) | fila con el texto a la izquierda y dos botones a la derecha, ambos de 44 px de alto (la acción que arregla y «Dar por visto»), separada por una línea inferior de 1 px. En móvil, el texto arriba y los botones debajo. Lleva el texto del aviso, nunca solo un color |
| **Aviso con elección de longitud** (añadido por la spec 009) | el aviso con dos acciones con el texto arriba y las dos opciones debajo, de igual ancho («Mantener la longitud» y «Que Horma lo sintetice») |
| **Lectores de «Cómo lo leerán»** (añadido por la spec 013) | dentro de un panel, una fila por lector: etiqueta en mono, una frase en tinta y peso 600 (en color de error si algo falla, con el texto diciendo qué) y debajo, si las hay, las mejoras en lista y «Leído antes de tus cambios» en apagado. Desde 901 px, la etiqueta a la izquierda (14 rem) y el texto a la derecha; en móvil, apiladas. Sin las palabras de RF-6.8 |
| **Ideas para medirlo** (añadido por la spec 013) | dentro de un aviso de Perfil, un botón secundario de 44 px que abre debajo dos listas de preguntas con su título en mono («Para cualquier puesto» al momento, «Para este puesto» cuando llegan) y una línea apagada que dice que son solo preguntas y no entran en el CV. Se cierra con el mismo botón. En un aviso agrupado, una por experiencia, bajo su fila |
| **Editor con formato** (añadido por la spec 013) | hoja editable con la cara del **Documento** (borde de 1 px en línea, tipografía del cuerpo, anchura de lectura), foco visible, `role="textbox"` con `aria-multiline` y `aria-label`; encima, para el CV, una fila de botones secundarios de 44 px («Negrita», «Lista», «Título»). La carta no lleva barra: solo párrafos. Lo pegado entra sin formato. Por dentro guarda el mismo Markdown |
| **Selector de diseño** (añadido por la spec 013) | campo de selección de 44 px con su etiqueta encima («Diseño del PDF», en mono), de ancho máximo 24 rem, y debajo una línea apagada que describe el diseño elegido. Va junto a «Aprobar y descargar», a «Descargar CV/carta» y a «Descargar PDF» de Perfil, y Horma recuerda el último |
| **Indicador de avance** (añadido por la spec 010) | Retirado: la cabecera no muestra ningún indicador; el avance se ve solo en la pantalla de la tarea, con la barra de avance (RF-10.8, spec 010) |
| **Barra de rango** (añadida por la spec 011) | un solo control para un mínimo y un máximo: pista de 6 px sin borde, tramo elegido en el color de relleno, dos tiradores con zona táctil de 44 px y sus dos números en mono a los lados. El mínimo no pasa del máximo. Se maneja con el teclado (flechas) y cada tirador lleva su `aria-label`. Etiqueta encima, como un campo |
| **Menú de apartados** (añadido por la spec 020, RF-20.16) | un `<nav>` con `aria-label` para moverse entre las vistas de una pantalla. Desde 900 px, columna de unos 14 rem a la izquierda de la vista: un enlace por apartado de al menos 44 px de alto, en el texto del cuerpo, con su contador a la derecha (tamaño fijo, RF-6.4b; sin contador a 0; con su palabra para el lector de pantalla); el activo lleva `aria-current="page"`, una línea izquierda de 3 px en tinta (lima en oscuro) y peso 700. Por debajo de 900 px, una lista editorial con una fila por apartado, su contador y el chevrón; la vista abierta lleva el enlace «← Perfil» arriba |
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
  1. h1 «Ofertas», con «+ Añadir oferta» (RF-10.6b), y entradilla: «Ofertas ya revisadas, sin fraudes ni
     ofertas fantasma, para tu perfil». Si hay titular, va detrás de dos puntos.
  2. «Qué buscas» y la vista (compatibilidad, «Ordenar por» y «Mostrar»): RF-8.4 y RF-8.4c (spec 008).
  3. Contador «N ofertas» (con «· M sin compatibilidad en total» si las hay) con `aria-live` y el plegable
     «Cómo leer las recomendaciones».
  4. La lista.
- **RF-6.5b** *(Spec 021: la tabla pasa a tarjetas, RF-21.27, al construirse su bloque O.)* En escritorio (≥ 900 px), la lista DEBERÁ ser una tabla con estas columnas:
  - Oferta · Puesto · Compatibilidad · Salario · Lugar · Publicado, más el chevrón.
  - Cada cabecera lleva su ayuda «?» con los textos actuales.
  - NO DEBERÁ aparecer «Condiciones» (RF-5.2). *(Ampliado por la spec 012, RF-12.25: una línea junto a la nota.)*
- **RF-6.5c** Celdas:
  - **Oferta:** título de 21 px, que enlaza a la oferta, y la empresa en apagado. Debajo, la
    atribución de la fuente, o «Añadida por ti» y el aviso del auditor si los hay. Sin logotipo.
  - **Puesto:** la etiqueta de la familia y el nivel.
  - **Compatibilidad:** la barra y la nota. Sin nota, «Sin compatibilidad» (RF-10.2b) en cursiva y apagado. Debajo, en este orden:
    veredicto, condiciones que faltan, «Pide menos de lo que tienes», «Mi valoración» y su motivo (D-130).
  - **Salario:** el literal de la oferta, o «No publicado» en apagado (P17 de la fase 2).
  - **Lugar** y **Publicado.**
  - Salario, lugar y fecha DEBERÁN llevar la misma letra y color (salvo «No publicado», en apagado), y la primera
    línea de cada columna DEBERÁ quedar a la misma altura (RF-6.4b, D-130).
- **RF-6.5d** Al desplegar una fila DEBERÁ verse:
  - **A la izquierda**, en un máximo de 64 caracteres de ancho:
    - la etiqueta «Por qué te la recomendamos»;
    - la explicación en 17 px;
    - las citas del perfil y de la oferta;
    - los avisos de nota desfasada o de explicación retirada;
    - la corrección enviada, si la hay.
  - **A la derecha:**
    - «Corregir explicación» (secundario), que abre el formulario de corrección actual;
    - «Preparar candidatura» (primario), con su caso «Preparar otra igualmente»; con una candidatura
      abierta, «Ver candidatura» (RF-8.6);
    - «Ver oferta original» (RF-8.3) y «Descartar» (RF-8.6b).
  - SI la oferta no tiene nota, DEBERÁ verse el texto que lo explica y «Puntuar ahora» (RF-8.5e, RF-10.6d).
  - Pueden quedar varias filas abiertas. La primera sale desplegada.
- **RF-6.5e** *(Spec 021: lo sustituye RF-21.27 al construirse su bloque O.)* En móvil (< 900 px), cada oferta DEBERÁ verse como una tarjeta (`<article>`) sin caja,
  con una línea inferior. Contenido, en este orden:
  1. Título y empresa, con el chevrón a la derecha.
  2. La etiqueta de puesto y el nivel.
  3. «Compatibilidad», con la barra, la nota y sus líneas (RF-6.5c).
  4. «Salario» y «Lugar», en dos columnas iguales.
  5. «Publicado».
     Los cuatro datos DEBERÁN llevar el mismo rótulo que las cabeceras de la tabla y la misma letra (D-130).
  6. Al desplegar: la explicación y, a todo el ancho, «Preparar candidatura» y luego «Corregir
     explicación», ambos de 48 px.

  En Ofertas, «Ordenar por» y «Mostrar» DEBERÁN ocupar cada uno todo el ancho, para leerse enteros (D-130).
- **RF-6.5f** — Sustituido por RF-8.4c y RF-8.5 (spec 008), igual que RF-2.15c.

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
- **RF-6.7** Todo texto DEBERÁ tener un contraste de al menos 4,5:1 (3:1 para el texto grande y los
  bordes de los controles), en claro y en oscuro.
- **RF-6.7b** Todo objetivo táctil DEBERÁ medir al menos 44 × 44 px, incluidas las ayudas «?» y los
  chevrones.
- **RF-6.7c** El foco DEBERÁ verse siempre: contorno de 3 px en acento fuerte, separado 2 px.
- **RF-6.7d** — Sustituido por RF-21.2 (spec 021).
- **RF-6.7e** El color NUNCA DEBERÁ ser la única señal: los puestos, las notas, los estados, las
  diferencias y los avisos siempre llevan texto.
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

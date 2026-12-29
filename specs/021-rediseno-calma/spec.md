---
type: spec
title: Rediseño «Calma» y «Avísame» — Especificación
description: Requisitos en EARS de la spec 021 (paso 13 del PRD) — aspecto en calma con el acento en una sola variable, menú flotante con cinco destinos, cada pantalla con menos texto y una acción principal, la entrevista como conversación, la portada con precios y «Avísame».
tags: [spec, frontend, rediseno, accesibilidad, correo, privacidad]
status: active
sources: [./clarifications.md, ../prd.md, ../system.md, ../006-rediseno-2c/spec.md, ../020-perfil-cuenta/spec.md]
generated: { at: 2026-12-23 }
verified: { by: human, at: 2026-12-23 }
stale_after: null
---

# Rediseño «Calma» y «Avísame» — Especificación

El estado está en [specs/index.md](../index.md).

**PRD:** paso 13 · RF-023 (rediseño), RF-024 («Avísame») y RF-025 (demo pública); cambian de sitio, no de función, RF-012 y RF-014 ·
NFR-04 (privacidad), NFR-09 (usabilidad y accesibilidad) y NFR-10 (gasto) · mejora cómo se ven US-001, US-002,
US-003, US-004 y US-008; «Avísame» prepara US-006.

## Contexto
La auditoría F31 encontró 31 problemas (R1 a R31) con una causa común: cada pantalla enseña todo a la vez, con el mismo
peso. Quien entra por primera vez no sabe qué hacer. Esta spec cambia el aspecto, el orden y la cantidad de texto; no
cambia lo que Horma hace. Son nuevos «Avísame» y la demo pública.

**Qué quita:** la cabecera de dos filas del móvil, el tablero de seis columnas, la cabecera de tabla con seis ayudas
«?», las cinco vistas de Perfil con su menú lateral, la caja fija «Ver un ejemplo / Tengo un código», el interruptor
del envío en «Qué buscas», los subtítulos de pantalla y los datos vacíos («No publicado», «—»).

## Requisitos (EARS)

### B · Base visual (R23; cambia RF-6.1 a 6.2c)
- **RF-21.1** Todo lo que lleve color (barras de compatibilidad y de avance, deslizador, etiquetas, botones, pestaña
  activa y casillas marcadas) DEBERÁ usar un solo acento, el token `--accent` (`#2BDFE1`, D-416), con texto oscuro
  encima. Ningún otro token ni archivo de la web DEBERÁ repetir ese valor (salvo el logo y los iconos). Los textos y
  enlaces DEBERÁN ir en el color del texto, y los errores, en rojo. *(Cambia RF-6.1b y 6.1c.)*
- **RF-21.1b** *(Logo, D-417, D-420 y D-423.)* La marca DEBERÁ ser la H sin borde en el acento, sobre claro y sobre
  oscuro, junto a «Horma» en la cabecera de todas las pantallas: el nombre a 32 px y la H a 30. En la portada, a 60 y
  54 px (44 y 40 por debajo de 900 px), alineados con el borde izquierdo del texto (D-432). Los iconos (pestaña, app instalada y iPhone) DEBERÁN ser todos
  el mismo: la H en el acento sobre fondo claro (`#FBFBFB`). DEBERÁN ser SVG en la pestaña y en la app, y PNG
  o ICO dibujados a cada tamaño donde no se admite SVG. Su dirección DEBERÁ llevar una versión, que cambia con el dibujo.
- **RF-21.2** Ninguna pantalla, Admin incluido, DEBERÁ llevar bordes ni líneas separadoras (D-416). El color NUNCA
  DEBERÁ ser la única señal: lo elegido va además en peso 700. Los únicos
  trazos son el contorno de foco del teclado (RF-6.7c), los iconos (chevrones) y el contorno gris de las casillas sin
  marcar. *(Sustituye RF-6.7d.)*

  | Tema | Fondo | Zonas (paneles y lo que agrupa) | Texto |
  |---|---|---|---|
  | Claro | `#FBFBFB` | `#FFFFFF`, con sombra leve | `#1A1C1E` |
  | Oscuro | `#0F1113` | `#1A1D20`, sin sombra | claro, neutro |

  Los demás grises DEBERÁN ser neutros.
- **RF-21.3** Los radios DEBERÁN salir de cuatro tokens: 8 px (campos), 12 px (botones y paneles), 20 px (ventanas y
  menú) y píldora (chips). *(Sustituye el radio 0 de la 006.)*
- **RF-21.4** Los campos y los botones secundarios DEBERÁN distinguirse por su relleno gris (`--surface-2`); los
  paneles y tarjetas, por su fondo y, en claro, una sombra leve. Lo que flota (menú, ventanas y globos) DEBERÁ llevar
  la sombra mayor. Las dos, desde un token.
- **RF-21.5** *(Cambia RF-6.2 y 6.2c.)* El título de pantalla DEBERÁ medir 36 px (28 en móvil) y las etiquetas, 13 px, sin
  mayúsculas ni letra monoespaciada. La monoespaciada DEBERÁ quedar para cifras y Admin.
- **RF-21.6** Cada vista DEBERÁ tener como mucho un botón de color a la vez. Los demás, secundarios o de texto.
- **RF-21.7** El aviso de error (`#aviso`) DEBERÁ verse entero, sin tapar ni cortar lo que tiene debajo, a 1280 y 390 px.
- **RF-21.8** Admin DEBERÁ recibir los tokens nuevos sin cambiar de estructura.
- **RF-21.9** Los componentes nuevos (menú flotante, chips, panel lateral, tarjeta de oferta, conversación y pestañas de
  vista) DEBERÁN entrar en la guía de la 006 en la misma tarea que los usa (RF-6.4, RF-6.9).

### N · Menú flotante (R31; sustituye RF-20.23, 20.26 y 20.27, y RF-6.3 en lo del usuario)
- **RF-21.10** El menú DEBERÁ tener cinco destinos, con icono y nombre: **Ofertas · Candidaturas · Entrevista · Perfil ·
  Cuenta**. El activo DEBERÁ llevar `aria-current="page"` y una señal que no sea solo color (RF-6.7e).
- **RF-21.11** Desde 900 px, DEBERÁ flotar a la izquierda, fijo, con la marca arriba y el botón de tema abajo (y «Admin»,
  para quien lo sea).
- **RF-21.12** Por debajo de 900 px, DEBERÁ ser una barra flotante abajo con los cinco destinos en una línea, sin cortar
  ninguno a 390 px ni a 320 px. La marca y el tema DEBERÁN ir arriba en una sola fila que no queda fija.
- **RF-21.13** El menú NO DEBERÁ tapar contenido ni el elemento con foco (WCAG 2.4.11): el contenido reserva su alto y
  `scroll-padding` lo cuenta. MIENTRAS se escribe en un campo con el teclado del móvil abierto, la barra DEBERÁ
  ocultarse. Con menos de 500 px de alto, NO DEBERÁ ir fija.
- **RF-21.14** El botón de tema DEBERÁ ser un sol o una luna, con nombre accesible («Cambiar a tema oscuro» o «… claro»).
  *(Cambia RF-20.25: el tema sale de Cuenta.)*
- **RF-21.15** SI hay candidaturas en «Te toca a ti», Candidaturas DEBERÁ llevar su número en el menú, leído también por el
  lector de pantalla.
- **RF-21.16** `/entrevista` y `/envio-automatico` DEBERÁN existir; `/perfil/entrevista` y `/perfil/por-hacer` DEBERÁN
  redirigir a `/entrevista` y a `/perfil`.

### P · Perfil (R6 a R9; sustituye RF-20.6, 20.9 y 20.10; cambia RF-20.7, 20.8, 20.11, 20.13, 20.14 y RF-10.5)
- **RF-21.17** Con perfil, Perfil DEBERÁ tener tres pestañas: **Tu perfil** (`/perfil`), **Documentos**
  (`/perfil/documentos`) y **Cómo escribes** (`/perfil/como-escribes`). El botón de atrás DEBERÁ funcionar entre ellas.
- **RF-21.18** «Por hacer» DEBERÁ ir arriba en «Tu perfil» con las tres primeras tareas y «Ver las demás (N)» arriba a la
  derecha. Cada tarea DEBERÁ ir en una línea: la frase y, a su derecha, «Dar por visto» y su botón; por debajo de
  600 px, los botones, debajo. Solo la primera DEBERÁ llevar botón de color. Sin tareas, NO DEBERÁ verse. *(D-432.)*
- **RF-21.18b** «Tus datos» DEBERÁ decir cada cosa en una línea, sin tarjetas dentro de la suya: el contacto (con «Salen
  arriba en tus CV y cartas. La IA no los ve.»), el género de los puestos y lo que Horma busca, con su enlace de texto a
  la derecha; las secciones con contenido, plegadas con su título; las vacías, juntas en «Aún vacío», y cada nombre
  DEBERÁ abrir su «Añadir». *(D-432.)*
- **RF-21.19** Cada tarea DEBERÁ decirse con una frase («Cuenta qué hiciste entre 2019 y 2020»), sin las etiquetas internas
  «Hueco», «Sin cifras», «Sin resumen» ni «Sin descripción».
- **RF-21.20** Sin perfil, «Sube tu CV» DEBERÁ enseñar el título, el campo del nombre, el archivo y el botón. El aviso de
  RF-15.20 DEBERÁ ir plegado **encima** del botón: a la vista, su primera frase («Horma lee tu CV con un modelo de IA
  (Claude, de Anthropic, en EE. UU.) para crear tu perfil.») y «Qué enviamos y qué no», que abre el resto.

### C · Cuenta y «Envío automático» (R29 y R30; cambia RF-20.25, RF-11.2b, 11.5 y RF-16.7b)
- **RF-21.21** *(D-432.)* «Cuenta» DEBERÁ tener, en este orden: quién ha entrado (el nombre guardado y el correo; sin
  nombre, solo el correo), con «entras con Google» y «Salir»; **Tu Horma** (envío automático con su estado y su enlace,
  y «Tengo un código»); y **Privacidad y datos** (consentimientos, descargar, borrar y, en una fila al final, los
  enlaces legales). Una línea por cosa. «Tus compras» (RF-19.14) y «Correo con tus ofertas nuevas» (RF-15.29) DEBERÁN
  ir entre «Tu Horma» y «Privacidad y datos» cuando existan.
- **RF-21.22** «Envío automático» DEBERÁ tener su página, enlazada desde Cuenta y Candidaturas, con tres secciones:
  **Cuándo** (mínimo, tope diario, hora y días), **Qué puestos** y **Respuestas y permisos** (todo lo demás de RF-11.5).
- **RF-21.23** El envío DEBERÁ encenderse en un solo sitio: el interruptor de esa página. «Envíala por mí» (una oferta) sigue
  en el detalle. La ventana de confirmación de RF-11.2c DEBERÁ salir igual que hoy, con sus textos sin plegar.
- **RF-21.24** «Incluir preguntas difíciles» DEBERÁ pasar a los ajustes de Entrevista.

### O · Ofertas (R10 a R18; cambia RF-6.5 a 6.5e, RF-8.4c y 8.6c)
- **RF-21.25** Encima de la lista DEBERÁ haber una sola fila: buscador, «Filtros», orden y «Añadir oferta». Debajo, los chips
  **Nuevas · Guardadas · Con candidatura · Descartadas**, cada uno con su número. Los filtros puestos que esconden
  ofertas DEBERÁN verse, con «Quitar».
- **RF-21.26** «Filtros» DEBERÁ abrir un panel lateral (a pantalla completa en el móvil) con «Qué buscas» en seis secciones
  plegables, cada una con cuántos filtros tiene puestos: **Puestos y sector · Lugar** (lugares y país) **· Contrato y
  jornada** (los dos grupos, con «Solo las que lo dicen» en cada uno, RF-14.41) **· Nivel e idiomas · Condiciones ·
  Excluir**. Debajo, la compatibilidad mínima y máxima, «Añadidas por mí» y «Empleo público». Guardar DEBERÁ hacer lo
  mismo que hoy.
- **RF-21.27** Cada oferta DEBERÁ ser una tarjeta con: título, empresa y lugar; la nota con su palabra (RF-12.17); el primer
  motivo; y, si constan, sueldo y fecha. Lo que la oferta no dice NO DEBERÁ ocupar sitio, SALVO las condiciones marcadas
  por el usuario (RF-12.25).
- **RF-21.28** NO DEBERÁN plegarse en la tarjeta: «Es trabajo por cuenta propia…» (D-323), el aviso del auditor, los
  requisitos eliminatorios (RF-13.23), la cita obligatoria de la fuente (RF-5.5d) ni la nota puesta por el usuario.
- **RF-21.29** El detalle DEBERÁ tener una acción de color, «Preparar candidatura» (o la que toque, RF-17.15 a 17.21), y un
  secundario, «Ver oferta original». «Guardar», «Descartar», «Corregir explicación» y «Envíala por mí» DEBERÁN ir en
  «Más».
- **RF-21.30** El porqué DEBERÁ verse en dos listas: los motivos, bajo el título de RF-12.41; y «Te falta o no consta», con
  los eliminatorios, lo exigido que no consta (RF-12.40) y las condiciones (RF-12.25). Las citas DEBERÁN ir en «De dónde
  sale». Todo con los datos de hoy, sin llamar al modelo.
- **RF-21.31** «Sin carta, solo el CV» DEBERÁ elegirse al preparar, no antes.
- **RF-21.32** «Añadir oferta» DEBERÁ pedir una sola cosa a la vista (la dirección o el texto). El aviso del servicio externo
  que lee la dirección DEBERÁ verse entero, encima del botón.

### E · Entrevista (R25 a R27; sustituye RF-20.17 y 20.18; cambia RF-20.20 y 20.21, y RF-16.13 y 16.38)
- **RF-21.33** «Entrevista» DEBERÁ ser una conversación en una columna de lectura (unos 640 px): las preguntas de Horma, las
  respuestas del usuario y, abajo, la caja para responder. Las ya respondidas DEBERÁN verse plegadas a dos líneas, con
  «Editar» y «Borrar».
- **RF-21.34** Arriba DEBERÁ ir «Pregunta 3 de 11» con una barra fina.
- **RF-21.35** El aviso de datos delicados DEBERÁ ser el primer mensaje, entero, antes de poder responder; después, una línea
  fija junto a la caja: «Cuenta solo lo profesional».
- **RF-21.36** La caja DEBERÁ tener el micrófono y enviar (con nombre accesible «Guardar y seguir»); bajo ella, «Saltar»,
  «Prefiero no contarlo» (donde lo hay hoy) y «Terminar por hoy» (RF-20.19). El contador DEBERÁ verse solo cerca del
  máximo.
- **RF-21.37** Encima de la caja DEBERÁN ir los chips «Dame una orientación» (RF-16.38) e «Ideas para medir mis logros»
  (RF-16.11). La orientación DEBERÁ conservar su rótulo «Una orientación, no tu respuesta» y su línea.
- **RF-21.38** El aviso de la nube (RF-16.22) DEBERÁ salir entero antes del primer uso; el del modo del dictado, justo encima
  de la caja al dictar.
- **RF-21.39** SI la entrevista no carga, DEBERÁ verse qué ha pasado y «Reintentar», nunca una pantalla en blanco. Lo escrito
  sin enviar NO DEBERÁ perderse.

### D · Candidaturas (R21 y R22; sustituye RF-3.10 en lo del tablero; cambia RF-11.22 y RF-17.14b)
- **RF-21.40** Las candidaturas DEBERÁN verse en una sola lista, con «Te toca a ti» primero, y los chips **Te toca · En marcha ·
  Enviadas · Cerradas**, cada uno con su número. El estado de cada una sigue siendo el de RF-10.7.
- **RF-21.41** «Te toca a ti» DEBERÁ reunir lo de «Pendientes de ti» (RF-11.10), «Por revisar» y «Lista para enviar», y decir
  en una frase qué hacer, con un botón.
- **RF-21.42** El envío automático DEBERÁ ocupar una línea: si está activo, «Hoy: 1 de 3», «Parar todo» y «Ajustes». «Parar
  todo» NO DEBERÁ plegarse (RF-11.22b). MIENTRAS sea modo de prueba, «Prueba: no sale a ninguna empresa» DEBERÁ seguir a la
  vista en esa línea y en cada envío.
- **RF-21.43** El registro de cada envío DEBERÁ abrirse desde su candidatura. «Ver un ejemplo» DEBERÁ verse solo sin
  candidaturas.

### W · Portada (R1 a R5; sustituye RF-8.1b; cambia RF-10.1 y 10.1b)
- **RF-21.44** La portada DEBERÁ tener, en este orden: titular, una frase y «Continuar con Google», con una imagen real de
  una oferta puntuada; tres funciones con su imagen («Sabes por qué encaja», «Tu CV y tu carta para cada oferta», «Una
  entrevista que te pregunta lo que tu CV no cuenta»); tres garantías; cómo empezar; precios; privacidad en una línea y
  pie.
- **RF-21.44b** *(D-433.)* Cada una de las tres funciones DEBERÁ ir en una banda a todo el ancho de la ventana, en este
  orden: acento (`--accent`, con el texto en `--on-accent`), gris (`--surface-2`) y blanco (`--surface`). Las bandas
  DEBERÁN separarse entre sí y del fondo con un borde curvo y suave, sin líneas rectas ni desbordes a lo ancho, con los
  colores de `tokens.css`, en los dos temas. El resto de la portada no cambia.
- **RF-21.45** Las imágenes DEBERÁN salir de pantallas de Horma con los datos inventados de la demo (RF-21.65),
  servidas por Horma, con texto alternativo y tamaño reservado. La portada NO DEBERÁ decir nada que Horma no haga hoy (P9), tampoco el envío automático.
- **RF-21.46** La línea «Al entrar aceptas…» (RF-19.23) DEBERÁ verse entera junto a **cada** botón de entrar.
- **RF-21.47** Los precios DEBERÁN decir, a la vista: «Todavía no se vende» y, por opción, lo que incluye:
  - «Pase de 30 días · 12,99 € (IVA incluido) · 20 candidaturas · No se renueva solo.»
  - «Paquete de 5 candidaturas · 3,99 € (IVA incluido) · No caduca.»

### A · «Avísame cuando se pueda comprar» (D-394 y D-399; NFR-04; RF-024)
- **RF-21.48** *(Interruptor.)* «Avísame» DEBERÁ depender de `HORMA_AVISAME`, apagado de fábrica. Apagado, la portada enseña
  los precios sin botón y las rutas responden 404,
  salvo la de borrarse (y su página), que DEBERÁ funcionar siempre (RF-21.53); el borrado por plazo y por rebote o queja
  sigue (RF-21.55; S25).
- **RF-21.49** *(Clics.)* CUANDO alguien pulse «Avísame cuando se pueda comprar», Horma DEBERÁ sumar uno al contador de ese
  plan y día, una vez por carga de página, sin guardar IP, cookie ni identificador, y abrir el formulario.
- **RF-21.50** *(Formulario.)* DEBERÁ tener el correo, la casilla sin marcar y el botón, con estos textos:
  > Tu correo
  > ☐ Quiero que Horma me escriba una vez, cuando se pueda comprar. He leído la [política de privacidad].
  > **Avísame**
  > No es una reserva ni te compromete a nada. Puedes borrarte cuando quieras.

  Sin la casilla, NO DEBERÁ enviarse nada y DEBERÁ decir por qué.
- **RF-21.51** *(Confirmación.)* Al enviarlo, Horma DEBERÁ mandar el correo de confirmación, **no guardar la dirección** y
  decir siempre lo mismo: «Te hemos enviado un correo. Ábrelo y confirma para que te avisemos.». El enlace DEBERÁ caducar a
  las 48 horas.
  > **Asunto:** Confirma que quieres que te avisemos
  > Hola:
  > Alguien ha pedido en hormajobs.com que te escribamos cuando se pueda comprar [el pase de 30 días / el paquete de 5
  > candidaturas]. Si has sido tú, confírmalo aquí (el enlace vale 48 horas): [enlace]
  > Si no has sido tú, no hagas nada: no hemos guardado tu correo.
  > ¿Ya lo habías confirmado y no quieres el aviso? Bórrate aquí: [enlace]
  > Horma · [política de privacidad]
- **RF-21.52** *(Alta.)* Abrir el enlace DEBERÁ enseñar una página con «Sí, avisadme». Solo al pulsarlo DEBERÁ guardarse: el
  correo cifrado, su huella con clave (para no repetirlo), el plan, la versión del consentimiento y la fecha. Hay una
  sola fila por correo: confirmar otra vez, aunque sea para el otro plan, solo la pone al día. El correo NO DEBERÁ ir en claro en la dirección, ni en los registros.
- **RF-21.53** *(Baja.)* Los dos correos DEBERÁN llevar un enlace para borrarse, sin caducidad y sin entrar en Horma. Al pulsar
  «Borrar mi correo», la fila DEBERÁ borrarse al momento y decir: «Hecho. Hemos borrado tu correo y no te escribiremos.»,
  también si no estaba.
- **RF-21.54** *(Aviso único.)* CUANDO la administradora abra la venta (019) y pulse «Avisar a quien lo pidió», Horma DEBERÁ
  enviar un solo correo a cada uno y borrar su dirección al salir. NUNCA DEBERÁ enviarse dos veces: ante un corte a medias,
  esa fila NO se reintenta y se borra en su plazo.
  > **Asunto:** Ya se puede comprar en Horma
  > Hola:
  > Nos pediste que te avisáramos: ya se puede comprar [el pase de 30 días, 12,99 € / el paquete de 5 candidaturas,
  > 3,99 €], IVA incluido. Está en hormajobs.com.
  > Este es el único correo que te enviamos por esto: al enviártelo borramos tu dirección.
  > ¿Quieres asegurarte? Bórrala aquí: [enlace]
  > Horma · [política de privacidad]
- **RF-21.55** *(Plazo.)* Un correo confirmado DEBERÁ borrarse al avisarle, al darse de baja, si rebota o se queja, o a los
  6 meses de confirmarlo, lo que llegue antes. En las copias de seguridad desaparece 14 días después.
- **RF-21.56** *(Abusos.)* DEBERÁ haber tres topes: por IP (5 peticiones por hora), por dirección (1 correo cada 24 h, sin
  decirlo) y en total (100 correos de confirmación al día). Al llegar al total, DEBERÁ dejar de enviar, avisar a la
  administradora y decir: «Ahora mismo no podemos apuntarte. Prueba mañana.». Las rutas DEBERÁN rechazar peticiones de otro
  origen.
- **RF-21.57** *(Matiza RT-20.)* Los dos correos DEBERÁN poder salir con `HORMA_ENVIO_MODO` en `prueba`: el de confirmación,
  solo a la dirección recién pedida; el de aviso, solo a direcciones confirmadas. Ningún otro correo ni texto DEBERÁ usar
  esa excepción.
- **RF-21.58** *(Medir.)* Admin › Costes DEBERÁ enseñar por plan: clics, correos de confirmación enviados y confirmados, con
  «Son clics, no personas». Los números DEBERÁN quedarse al borrar los correos.
- **RF-21.59** *(Política.)* La política DEBERÁ explicarlo **antes** de encenderse, y la lista de proveedores DEBERÁ añadir esta
  finalidad a Amazon:
  > **Si pides que te avisemos.** Si dejas tu correo en la portada para saber cuándo se puede comprar, lo usamos solo para
  > eso, con tu consentimiento. No lo guardamos hasta que lo confirmas desde el correo que te enviamos. Va cifrado, y lo
  > borramos al avisarte, cuando te des de baja o, como mucho, a los 6 meses; en las copias de seguridad desaparece 14
  > días después. Lo envía Amazon, en Irlanda. También contamos cuántas veces se pulsa cada botón, sin saber quién lo
  > pulsa.

### L · Textos legales y consentimientos
- **RF-21.60** Ningún texto legal ni de consentimiento DEBERÁ cambiar de contenido. Cada uno DEBERÁ quedar antes de la acción
  que cubre, en el orden de lectura y de teclado. Lo plegado DEBERÁ abrirse con teclado y dejar a la vista su idea
  principal.

  | Pantalla | Texto | Hoy | Quedará |
  |---|---|---|---|
  | Portada | «Al entrar aceptas…» (RF-19.23, del PR `condiciones`) | Junto al botón | Entero, junto a cada botón |
  | Perfil, sin CV | Aviso de la IA (RF-15.20) | Entero, bajo la subida | **Plegado**, encima del botón, con la primera frase a la vista |
  | Perfil, sin CV | «Tu nombre completo (… la IA no lo ve)» | Etiqueta del campo | Igual |
  | Documentos | Pregunta por el archivo original (015, bloque O) | Ventana al subir | Igual |
  | Ofertas | Servicio externo que lee la dirección | En la ventana de añadir | Entero, encima del botón |
  | Ofertas | Ventana de activación del envío (RF-11.2c) | Al encender en «Qué buscas» o con «Envíala por mí» | Igual; **se abre** desde «Envío automático» o desde «Más» |
  | Envío automático | Permiso de trabajo, datos guardados y su consentimiento (RF-11.5c) | Cuenta | **Se mueven** a «Respuestas y permisos», enteros |
  | Candidaturas | «Prueba: no sale a ninguna empresa» y permisos de cada pendiente | En el bloque del envío | **Se mueve** a la línea del envío; en cada pendiente, igual |
  | Entrevista | Datos delicados | Encima de la respuesta | **Se mueve** al primer mensaje, entero |
  | Entrevista | Dictado en la nube y en el dispositivo (RF-16.21, 16.22) | Al pulsar «Dictar» | Igual, encima de la caja |
  | Cuenta | Consentimientos, descargar, borrar y enlaces legales | Tres apartados | **Se juntan** en «Privacidad y datos», sin plegar |

### V · Comprobación (NFR-09)
- **RF-21.61** Cada pantalla DEBERÁ cumplir WCAG 2.2 AA y verse bien a 1280 y 390 px, en claro y en oscuro, sin
  desplazamiento horizontal, con objetivos de 44 px y sin fallos en `tests/auditoria.js`. Todo DEBERÁ poder hacerse con
  teclado, con el menú flotante a la vista.
- **RF-21.62** Todo texto que ve el usuario DEBERÁ hablar de «tú» y en masculino genérico (D-396), comprobado frase a
  frase: también lo que escribe el servidor (correos, avisos y condiciones). Ya vistos: «Autónoma o freelance» (el
  filtro y la línea de condiciones) y «tienes que estar de alta como autónoma». Los puestos sugeridos («Camarera»)
  salen de los datos de cada persona y NO DEBERÁN tocarse.
- **RF-21.63** Ninguna pantalla DEBERÁ pedir más datos al servidor que hoy al abrirse (RF-10.22), salvo el número del menú y, en «Cuenta», el nombre y el estado del envío (RF-21.21). Todos sus
  datos DEBERÁN llegar por `GET /api/…`, sin nada escrito por el servidor dentro del HTML: así funcionan igual con
  respuestas grabadas en ficheros.

### X · Demo pública (D-400; RF-025; NFR-04 y NFR-10)
- **RF-21.64** La demo DEBERÁ generarse con un solo comando, `node tests/demo.js`: copia las pantallas de Horma tal como son y
  graba las respuestas de la API en ficheros. Lo generado NO DEBERÁ versionarse.
- **RF-21.65** Los datos DEBERÁN salir de una base vacía y propia de la demo, con una persona, empresas, ofertas, CV, carta y
  entrevista inventados y escritos de antemano. NUNCA de la base de Mar ni del catálogo real. Sin llamar al modelo.
- **RF-21.66** La demo DEBERÁ ser solo ficheros: sin servidor, sin IA, sin cookies y sin ninguna petición fuera de su
  dirección, impedido también por su CSP. Horma NO DEBERÁ llevar código para la demo: lo único añadido es un fichero que
  contesta con lo grabado.
- **RF-21.67** Cada pantalla DEBERÁ llevar siempre a la vista «Demo con datos inventados». Se DEBERÁ poder navegar, filtrar y
  desplegar; los campos de texto y de archivo DEBERÁN estar desactivados, y lo que guardaría algo DEBERÁ decir «En la demo no
  se guarda nada».
- **RF-21.68** El comando DEBERÁ comprobar lo generado y, SI algo falla, borrarlo y decir qué: ni un correo que no acabe
  en `.test`, ni claves, ni `hormajobs.com`, ni una petición sin respuesta grabada o hacia fuera al recorrer
  todas las pantallas con un navegador.
- **RF-21.68b** *(Línea roja: «mis datos no se suben».)* Los datos de la responsable (nombre, NIF, domicilio y correo) NUNCA
  DEBERÁN salir en la demo, las capturas, las imágenes de la portada, el vídeo ni los ejemplos. La demo y las capturas
  DEBERÁN arrancar con una responsable inventada, fijada en el generador. La comprobación DEBERÁ fallar SI el bloque legal
  lleva cualquier otro valor, o SI en lo generado hay un NIF o NIE con formato válido que no sea el inventado o un correo
  que no acabe en `.test`. NO DEBERÁ leer ni guardar los datos reales en ningún sitio.
- **RF-21.69** La demo DEBERÁ recorrer Ofertas, el detalle, una candidatura revisada, Candidaturas, Entrevista, Perfil y
  Cuenta. Las páginas legales, Admin y la entrada con Google NO DEBERÁN estar.

## Fuera de alcance
- La línea «Hoy» (R28) y la Candidatura reordenada (R19, R20 y R24): mejora posterior.
- Un marcador para guardar cualquier oferta (S6) y separar los motivos a favor y en contra (S5).
- Admin, salvo los tokens (RF-21.8) y los números de «Avísame» (RF-21.58).
- El cobro: la 019. El montaje del vídeo de 2 minutos: lo graba Mar sobre la demo (T17).

## Puerta del paso 13
1. Cada requisito de arriba, con su test en verde en la CI.
2. Capturas de todas las pantallas a 1280 y 390 px, en claro y en oscuro, y auditoría sin fallos.
3. «Avísame» probado con un correo real de Mar: pedir, confirmar, borrarse.
4. La demo, regenerada con el diseño final y sin avisos de su comprobación.
5. Un lote de pruebas de Mar en el servidor.

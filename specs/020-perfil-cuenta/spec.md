---
type: spec
title: Perfil por vistas, la entrevista y Cuenta — Spec funcional
description: Requisitos en notación EARS de la spec 020 (paso 12 del PRD), salida de la auditoría de UX F23. Las once mejoras rápidas (la 2, pregunta de la entrevista en texto del cuerpo, y la 8, «Reutilizar respuestas» de una sola elección, cambian un RF); Perfil con un menú de cinco vistas y su dirección cada una (sustituye RF-10.5b y RF-10.5c); la entrevista como vista de Perfil, con «Terminar por hoy» (sustituye RF-16.29 y cambia RF-16.17, RF-16.21 y RF-16.28); y la pestaña «Cuenta», que sustituye a Configuración, con el tema y «Salir» dentro y la cabecera del móvil en dos filas (sustituye RF-10.1c y cambia RF-6.3, RF-6.3c y RF-15.17). D-329, D-330 y D-332. Sin modelo nuevo, sin migración y sin gasto.
tags: [spec, frontend, perfil, entrevista, cuenta, navegacion, accesibilidad]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../006-rediseno-2c/spec.md, ../010-simplificacion/spec.md, ../011-aplicacion-autonoma/spec.md, ../015-privacidad-cuenta/spec.md, ../016-entrevista/spec.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Perfil por vistas, la entrevista y Cuenta — Especificación

**PRD:** paso 12 · RF-022 · RF-012 y RF-014 (cambia cómo se ven) · NFR-09 · historias US-003 y US-008, sin historia
nueva. Decisiones: D-329 (menú en Perfil, entrevista como vista y «Cuenta»), D-330 (cuándo: las rápidas, ya; lo
demás, semanas 3 y 4 del carril A, antes de usuarias) y D-332 («Terminar por hoy»). Evidencia: informe F23
(documento de trabajo, fuera del repo). Supuestos: [clarifications.md](./clarifications.md).

## Contexto
Perfil reúne hoy siete bloques de tres naturalezas (lo que Horma sabe de ella, lo que le pide y lo que ella ha
subido) sin un primer paso, y mete en un plegable una entrevista de unos 25 minutos. Configuración solo se alcanza
por el nombre de la cabecera, que en el móvil es una inicial en un círculo. Esta spec no cambia qué hace Horma:
cambia dónde está cada cosa y cómo se lee. Perfil pasa a un menú de vistas, la entrevista ocupa una de ellas y
Configuración pasa a ser la cuarta pestaña, «Cuenta».

## Requisitos (EARS)

### R · Mejoras rápidas (F23, apartado 7; D-330: se construyen ya)
- **RF-20.1** *(Rápida 2; cambia RF-6.2c.)* La pregunta en curso de la entrevista DEBERÁ ir en el texto del cuerpo
  (Familjen Grotesk) a 21 px, peso 600, interlineado 1,3, sin tracking negativo, en tinta y sin mayúsculas forzadas,
  con un ancho máximo de 62 caracteres. Es un encabezado de la pregunta para el lector de pantalla.
- **RF-20.2** *(Rápida 2; cambia RF-6.2c.)* El estilo de etiqueta (DM Mono en mayúsculas) SOLO DEBERÁ usarse en
  etiquetas de hasta cuatro palabras: de campo, de cabecera de tabla y de título de bloque. Las preguntas, las
  frases y los textos de las casillas DEBERÁN ir en el texto del cuerpo.
- **RF-20.3** *(Rápida 8; sustituye RF-11.5b y cambia RF-11.2c.)* «Reutilizar respuestas» DEBERÁ ser una sola
  elección entre tres, en un grupo con su título (`fieldset` y `legend`):
  - «Nunca reutilizar», marcada de fábrica;
  - «Solo la misma pregunta»: el código reutiliza la respuesta de una pregunta con el mismo texto, normalizado;
  - «La misma o una parecida»: además, el agente reutiliza la de una pregunta parecida (RF-11.7, RF-11.8b).

  Siempre DEBERÁ haber una marcada, también en la ventana de activación (RF-11.2c). Lo guardado hoy se lee así:
  nada → «Nunca reutilizar»; solo la misma → «Solo la misma pregunta»; con la parecida → «La misma o una parecida».
- **RF-20.4** *(Rápida 6.)* Estos textos DEBERÁN cambiar:

  | Dónde | Hoy | Pasa a ser |
  |---|---|---|
  | Perfil, motivo de una pregunta pendiente | «Ambiguo» | «Una duda» |
  | Perfil, clasificación del CV | «Clasificación: sector · familia · nivel» | «Horma te busca ofertas de: familia · nivel», con el botón de texto «Cambiar», que abre «Qué buscas» en Ofertas |
  | Perfil, sección del perfil | «Otros» | «Otros datos» |
  | Perfil, «Subir archivo» | título, etiqueta «Archivo» y botón | sin la etiqueta visible «Archivo» (sigue para el lector de pantalla) |
  | Entrevista, modo del dictado | «Dictado en tu dispositivo», en color de error | el mismo texto, en tinta |
  | Ofertas, condición sin contrato | «No dice el contrato» | «No dice el tipo de contrato» |
  | Ofertas, sueldo no comparable | «Sueldo que no se puede comparar: 12 EUR por hora» | «12 EUR por hora: no podemos compararlo con tu sueldo mínimo» (lo escrito en la oferta, y la frase) |
  | Candidaturas, consentimiento | «Marcar la casilla» | «Doy mi permiso» |
  | Candidaturas, enlace a la regla | «Ver la regla» | «Ver cuándo envía Horma» |
  | Candidaturas, aviso del consentimiento | «Esto es un consentimiento: solo lo das tú.» | «Esto solo puedes aceptarlo tú.» |
  | Candidaturas, modo prueba | «Prueba: no sale a ninguna empresa», en cada fila | una sola vez, en el panel de arriba |
  | Candidatura, cerrar | «Cerrar», a todo el ancho | «Dar por cerrada», con el ancho de un botón; bajo «Borrar esta candidatura», la línea «Dar por cerrada la guarda en "Cerrada"; borrarla la quita de Horma.» |
  | Configuración, ajuste de la entrevista | «Incluir preguntas difíciles», en mono | el mismo texto, en el del cuerpo (RF-20.2) |

- **RF-20.5** Las demás rápidas corrigen lo ya especificado; DEBERÁN cumplir:

  | Rápida | Qué DEBERÁ pasar | Cumple |
  |---|---|---|
  | 1 | En el móvil, «Tu entrevista» va tras «Por resolver», no la primera. Deja de hacer falta con el bloque M | RF-16.29, RF-10.5b |
  | 3 | «Parar todo» es secundario en Candidaturas y en Configuración; su panel no lleva primario | RF-6.4 (un primario por bloque, para la acción buscada) |
  | 4 | El botón de tema dice el tema al que cambia: «Tema claro» con el oscuro puesto y «Tema oscuro» con el claro; `aria-pressed` según el tema puesto | RF-6.1d |
  | 5 | `scroll-padding-top` en la página con el alto de la cabecera fija: el foco nunca queda debajo | RF-6.7c (WCAG 2.4.11) |
  | 7 | Con la lista de Ofertas vacía por la vista de «Mostrar», decir dónde están y llevar a ellas: «No hay ofertas nuevas. Tienes 4 con candidatura» y «Verlas», que cambia «Mostrar» | RF-8.4c |
  | 9 | Los chevrones de los plegables de Perfil, alineados aunque no haya contador; «Añadir» del resumen, separado de la sección siguiente y con el ancho de un botón en el móvil. Deja de hacer falta con el bloque M | RF-6.4b |
  | 10 | En el móvil, un botón por fila si su texto pasa de 14 caracteres; dos por fila solo para parejas cortas («Ver», «Descargar»). Ningún botón parte su texto | RF-6.4b |
  | 11 | En el móvil, la oferta desplegada pone el primario primero y «Corregir explicación» al final | RF-6.5e |

### M · Perfil por vistas (mejora 12; D-329; sustituye RF-10.5b y RF-10.5c)
- **RF-20.6** *(Spec 021: lo sustituye RF-21.17 (tres pestañas) al construirse su bloque P.)* Con perfil, Perfil DEBERÁ tener cinco vistas, en este orden, y enseñar una cada vez:
  1. **Por hacer**, con el número de tareas;
  2. **Tu perfil**;
  3. **Tu CV y documentos**, con el número de documentos subidos;
  4. **Cómo escribes**;
  5. **Tu entrevista**, con el número de preguntas sin responder.

  Un contador a 0 NO DEBERÁ verse. Cada contador DEBERÁ leerse con su palabra en el lector de pantalla («4
  pendientes»).
- **RF-20.7** Cada vista DEBERÁ tener su dirección: `/perfil/por-hacer`, `/perfil/tu-perfil`, `/perfil/documentos`,
  `/perfil/como-escribes` y `/perfil/entrevista`. El botón de atrás del navegador y los enlaces desde otras pantallas
  DEBERÁN llevar a la vista. Una dirección que no existe DEBERÁ llevar a `/perfil`.
- **RF-20.8** CUANDO la usuaria abra `/perfil`, Horma DEBERÁ enseñar «Por hacer» SI tiene alguna tarea y, si no,
  «Tu perfil» (en el móvil, RF-20.10).
- **RF-20.9** *(Spec 021: lo sustituye RF-21.17 al construirse su bloque P.)* Desde 900 px, el menú DEBERÁ ir a la izquierda (unos 14 rem) y la vista a la derecha, con el resto
  del ancho. Cada apartado es un enlace de al menos 44 px de alto; el activo lleva `aria-current="page"`, una línea
  izquierda de 3 px y peso 700, de modo que no dependa solo del color (RF-6.7e).
- **RF-20.10** *(Spec 021: lo sustituye RF-21.17 al construirse su bloque P.)* Por debajo de 900 px, `/perfil` DEBERÁ enseñar «Por hacer» y, debajo, la lista de los otros cuatro
  apartados, una fila por apartado con su contador y un chevrón. Al tocar uno, se abre su vista con el enlace «←
  Perfil» arriba.
- **RF-20.11** *(D-425.)* «Por hacer» DEBERÁ reunir, una fila por tarea y con un solo botón cada una:
  - las preguntas pendientes de datos del perfil (RF-2.3), con «Responder»;
  - los avisos y huecos del CV (RF-9.1, RF-9.2, agrupados según RF-10.13), con «Corregir», que lleva a la vista y al
    dato; con «Añadir», en un hueco, que pregunta antes qué fue (RF-10.14i); o con «Elegir», en el de CV largo;
  - la entrevista sin empezar o con preguntas sin responder, con «Empezar» o «Continuar».

  Además del botón, cada aviso DEBERÁ tener como enlaces de texto «Dar por visto» (menos el de CV largo) y, si es de
  una sola experiencia sin cifras, «Ideas para medirlo» (RF-13.4b). Lo visto no vuelve mientras no cambie su causa
  (RF-9.2c). Sin tareas, no se ve (RF-21.18).
- **RF-20.12** *(D-425.)* «Tu perfil» DEBERÁ enseñar el contacto, el resumen y las secciones del perfil a todo el ancho
  de la vista (secciones plegables con su número y «Añadir»). Junto a los datos NO DEBERÁ haber avisos fijos. CUANDO se
  llegue a un dato desde «Corregir» o «Añadir», DEBERÁ verse junto a él el motivo (en un grupo, junto a cada
  experiencia afectada) y llevar el foco; con «Sin cifras», además, los ejemplos (RF-10.14k) e «Ideas para medirlo».
  El motivo DEBERÁ quitarse al guardar o al cambiar de pestaña.
- **RF-20.13** «Tu CV y documentos» DEBERÁ tener, en este orden:
  - la frase «Horma hace tu CV completo con tu perfil; tus documentos son lo que tú subiste.»;
  - **Tu CV completo** (RF-10.4), con «Ver» y «Descargar PDF», el aviso de CV largo con su elección de longitud
    (RF-10.5d) y el diseño y el color del PDF tras el plegable «Cambiar diseño»;
  - **Tus documentos**: por documento, su nombre, «Lo escribí yo» a la vista, «Ver» y el plegable «Más» con
    «Descargar» y «Borrar el original» (solo si hay original guardado; 015, RF-15.39 y 15.40, D-336), «Cambiar
    nombre», «Es una carta» (o «Es un CV») y «Borrar»;
  - al pie, «Subir archivos» (botón de archivo secundario, RF-10.18), que al acabar pregunta si guarda el original
    (015, RF-15.37; D-353).
- **RF-20.14** «Cómo escribes» DEBERÁ ser la de hoy, en su vista.
- **RF-20.15** Sin perfil, Perfil DEBERÁ seguir como RF-10.5: solo «Sube tu CV», sin menú. Las direcciones de las
  vistas DEBERÁN llevar a `/perfil`.
- **RF-20.16** El menú DEBERÁ construirse con el componente «Menú de apartados», que esta spec añade a la guía
  (RF-6.4, RF-6.9). El plegable «Más» usa el «Plegable» de la guía, sin componente nuevo.

### E · La entrevista como vista (mejora 18; D-329 y D-332; sustituye RF-16.29)
- **RF-20.17** *(Spec 021: lo sustituye RF-21.33 (página propia) al construirse su bloque E.)* «Tu entrevista» DEBERÁ ser la vista `/perfil/entrevista`, con ancho de lectura, con los estados de
  RF-16.29: sin empezar (RF-16.5), preparando (con la barra de avance), en curso y hecha. En curso, una pregunta por
  pantalla.
- **RF-20.18** *(Spec 021: lo sustituye RF-21.33 a 21.37 al construirse su bloque E.)* En curso, la vista DEBERÁ tener, de arriba abajo:
  1. la parte y el avance: «Tu trayectoria · pregunta 3 de 11»;
  2. la pregunta (RF-20.1) y «Lo ideal: lo que dirías en 1 o 2 minutos…» (RF-16.13);
  3. la respuesta con dictado (RF-16.20) y su contador;
  4. el primario «Guardar y seguir» y el secundario «Saltar por ahora»;
  5. una línea de ayuda, con botones de texto: «¿Te cuesta empezar?» «Ver una orientación» (la respuesta sugerida,
     RF-16.38; sustituye a «Ver respuesta sugerida») y, en una experiencia sin cifras, «Ideas para medir mis logros»
     (RF-16.11);
  6. una línea de salida, con botones de texto: «Prefiero no contarlo» (en los huecos y las incómodas, RF-16.18) y
     «Terminar por hoy»;
  7. «Tus respuestas (n)», plegado: ver y corregir lo ya contestado (RF-16.29, 10-dic).
- **RF-20.19** *(D-332; sustituye «He terminado» en RF-16.28.)* CUANDO la usuaria pulse «Terminar por hoy», Horma
  DEBERÁ guardar como respuesta lo que haya en el cuadro (como «Guardar y seguir»), volver a `/perfil` y, SI hay
  respuestas nuevas desde el último
  análisis de «Cómo escribes», reanalizarla si la guía no está editada u ofrecer «Actualizar con mi entrevista» si lo
  está (RF-16.28). La entrevista DEBERÁ seguir en curso: al volver, continúa en la primera pregunta sin responder.
  CUANDO no quede ninguna sin responder o sin «Prefiero no contarlo», DEBERÁ pasar a hecha, como hoy.
- **RF-20.20** *(Cambia RF-16.17.)* «Contar algo más» y la lista de respuestas («Editar» y «Borrar») DEBERÁN ir
  tras la última pregunta y en la vista hecha; sin empezar, «Contar algo más» va bajo «Empezar mi entrevista». El
  seguimiento (RF-16.10) va en la vista hecha y en «Por hacer».
- **RF-20.21** *(Cambia cuándo se ve RF-16.21.)* El aviso del modo del dictado DEBERÁ salir al pulsar «Dictar», no
  antes. El aviso de la nube (RF-16.22) sigue saliendo antes del primer uso.
- **RF-20.22** Al cambiar de pregunta, el foco DEBERÁ ir a la pregunta nueva y el avance DEBERÁ anunciarse
  (`aria-live`).

### C · Cuenta y cabecera (mejora 13; D-329)
- **RF-20.23** *(Spec 021: lo sustituye RF-21.10 (cinco destinos) al construirse su bloque N.)* *(Sustituye RF-10.1c.)* Las pestañas de la usuaria DEBERÁN ser cuatro: **Ofertas · Candidaturas ·
  Perfil · Cuenta**, más «Admin» para las administradoras.
- **RF-20.24** «Configuración» DEBERÁ llamarse «Cuenta» en toda Horma, en la dirección `/cuenta`. `/configuracion`
  DEBERÁ redirigir a `/cuenta` (como RF-10.1e). Donde una spec anterior diga «Configuración», se entiende «Cuenta».
- **RF-20.25** *(Spec 021: lo cambia RF-21.21 (dos bloques) al construirse su bloque C.)* *(Cambia RF-15.17. La spec 019 añade «Tus compras» tras «Esta sesión», RF-19.14.)* «Cuenta» DEBERÁ empezar por el apartado «Esta sesión», con el botón de tema
  (rápida 4) y «Salir», los dos secundarios. Debajo, lo de Configuración de hoy, en su orden: «Horma envía por ti»
  (RF-11.5), «Tu entrevista» (RF-16.7b), «Tus consentimientos», «Tus datos» y los enlaces legales (RF-15.17).
- **RF-20.26** *(Spec 021: lo sustituye RF-21.11 y 21.12 al construirse su bloque N.)* *(Cambia RF-6.3.)* La cabecera de la usuaria DEBERÁ llevar solo la marca y las pestañas: sin nombre,
  inicial, botón de tema ni «Salir». La de admin NO DEBERÁ cambiar (marca, tema y «Salir»).
- **RF-20.27** *(Spec 021: lo sustituye RF-21.12 y 21.13 al construirse su bloque N.)* *(Cambia RF-6.3c.)* Por debajo de 900 px, la cabecera DEBERÁ tener dos filas: la marca y, debajo, las
  pestañas (unos 100 px en total). Por debajo de 500 px de alto (horizontal o zoom), NO DEBERÁ ir fija.

### V · Comprobación (NFR-09)
- **RF-20.28** Cada vista de Perfil, la entrevista en sus estados y «Cuenta» DEBERÁN verse bien a 1280 y 390 px, en
  claro y en oscuro, con la simetría de RF-6.4b, sin las palabras de RF-6.8 y con el contraste y los 44 px de
  RF-6.7. `tests/capturas.js` DEBERÁ cubrirlas, y además Perfil sin CV, las esperas con barra de avance y los errores
  (F23, apartado 4).

## Fuera de alcance
- Las medianas 14 a 17 (h1 de 44 px en las pantallas de trabajo, «?» fuera del `<summary>`, «Qué buscas» con grupos
  plegados y guardado coherente en Cuenta) y «Candidaturas en una sola lista» (19): tras la prueba con las cinco
  personas (D-330).
- Menú lateral para la navegación principal: descartado (D-329); se revisa si hay más de cinco destinos.
- Ingesta de Admin más corta (F23, A1): solo la usa Mar.

## Puerta del paso 12
1. Bloque R: suite en verde y capturas revisadas a 1280 y 390 px, en claro y en oscuro.
2. Bloques M, E y C: suite en verde; capturas de RF-20.28 revisadas; auditoría automática de accesibilidad de la
   spec 006 sin fallos nuevos.
3. Lote de pruebas de Mar (D-262), en el servidor: Perfil por vistas en el escritorio y en el móvil, una sesión de
   entrevista con «Terminar por hoy» y vuelta, y «Cuenta» (tema, «Salir» y un consentimiento).

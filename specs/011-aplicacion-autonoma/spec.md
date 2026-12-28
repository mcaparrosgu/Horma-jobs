---
type: spec
title: aplicacion-autonoma — Spec funcional
description: Requisitos en notación EARS de la spec 011. Parte 1 (paso 1 del PRD, cerrada) — medición de destinos y mejoras pequeñas. Parte 2 (paso 7, firmada el 1-dic; D-178) — envío y correo en modo prueba, con regla, formulario, puerta, registro, portal de mentira, dirección de Horma con SES, alertas de empleo (D-214 y D-215, firmadas el 4-dic; D-307 a D-309, 9-dic: sin analizador al llegar, cruce con el catálogo, sin copia de las alertas y reenvío guiado), tanda y vigilancia, preparada para producción. Las alertas y seguir las respuestas, después de la prueba con las cinco personas (D-355, 12-dic). Parte 3 (paso 10) — solo el bloque J, el canal de Teamtailor sobre una copia de su formulario (D-429); el envío real espera a lo legal.
tags: [spec, envio, medicion, correo, formularios, frontend]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../006-rediseno-2c/spec.md, ../008-portada-ofertas/spec.md, ../012-matcher-puestos/spec.md, ../013-calidad-cv-carta/spec.md, ../014-ingesta-vigilancia/spec.md]
generated: { at: 2026-11-25 }
verified: { by: human, at: 2026-12-09 }
stale_after: null
---

# aplicacion-autonoma — Especificación

**PRD:** US-001, US-007 · RF-001 a RF-005, RF-016 · NFR-01, NFR-03, NFR-04, NFR-05, NFR-06, NFR-09 · R-01, R-02, R-05,
R-07 · RES-03, RES-04.

## Contexto
La spec 011 se construye en tres partes, cada una en su paso del [PRD](../prd.md):

| Parte | Paso del PRD | Qué | Estado |
|---|---|---|---|
| 1 | 1 | Medición de destinos y mejoras pequeñas | Firmada el 25-nov y cerrada |
| 2 | 7 | Envío y correo, en modo prueba | Escrita por adelantado (D-178) y firmada el 1-dic; ampliada el 4-dic (D-214, D-215), firmada; se construye tras los pasos 3, 11 (parte 1), 4 y 6 |
| 3 | 10 | Envío real | Bloque J (canal de Teamtailor sobre una copia; D-429): firmado el 28-dic (D-430), sin construir. El resto, sin especificar: espera a lo legal |

**Cuándo (D-355, 12-dic).** Dos trozos de la parte 2 se construyen después de la prueba con las cinco personas, sin
cambiar sus requisitos: seguir las respuestas (RF-11.19b, 11.20 y 11.20b), junto al envío real (paso 10), y las alertas
de empleo (bloque I, RF-11.36 a 11.36j). En el paso 7 quedan el buzón, la copia y la limpieza a los 30 días.

La parte 1 no envía nada, no añade llamadas al modelo y no cambia la constitución ni los requisitos transversales.
Sin aclaraciones propias: las decisiones son de Mar (23 y 25-nov) y se citan aquí. Las de la parte 2 están en
[clarifications.md](./clarifications.md).

# Parte 1 · Medición y mejoras pequeñas

## Requisitos (EARS)

### A · Medición de destinos (PRD RF-001)
- **RF-11.1** El sistema DEBERÁ contar, sin enviar nada, a qué portal lleva el enlace de cada oferta del
  catálogo y cuántas exigen cuenta, y enseñarlo en Admin y en la consola.
- **RF-11.1b** `resolver_destino` DEBERÁ reconocer el portal por la dirección final del enlace, siguiendo las
  redirecciones, y devolver un canal o «no automático». LinkedIn e Indeed
  DEBERÁN dar siempre «no automático»; InfoJobs y Welcome to the Jungle se resuelven como cualquier portal.
- **RF-11.1c** La medición NO DEBERÁ hacer ninguna petición que no sea `GET` ni llamar al modelo.

### M · Mejoras pequeñas (PRD RF-016)
Pedidas por Mar el 23-nov. No dependen de la medición.
- **RF-11.25** CUANDO Horma quite un dato personal que no guarda, la usuaria DEBERÁ ver el aviso «Hemos quitado
  un dato personal que Horma no guarda» en la pantalla donde ocurre. Hoy se genera y no se ve.
- **RF-11.25b** Calificar una fuente DEBERÁ terminar siempre con un resultado, «apta» o «no apta» con su
  motivo. SI la fuente responde 403 (hoy, Adzuna), el resultado DEBERÁ ser «no apta» con ese motivo, no un error.
- **RF-11.25c** *(Mar, 25-nov, D-032)* AL rehacer el perfil, lo que escribió la usuaria DEBERÁ pasar el mismo filtro
  de datos personales que el texto de sus CV (RT-09): lo que traiga un dato que Horma no guarda se quita y DEBERÁ
  salir el aviso de RF-11.25.
- **RF-11.26** Los botones de archivo DEBERÁN seguir la norma de los demás botones de la guía: primario si
  subir el archivo es la acción principal de la pantalla y secundario si no. «Subir mi CV» en Ofertas y
  «Elegir archivo» en Perfil DEBERÁN verse iguales en la misma situación.
- **RF-11.26b** En «Añadir oferta», el resaltado del bloque seleccionado DEBERÁ verse igual en sus cuatro lados.
- **RF-11.26c** Todas las barras (compatibilidad y avance) DEBERÁN dibujarse sin línea de borde.
- **RF-11.27** En Ofertas, la compatibilidad mínima y la máxima DEBERÁN elegirse con una sola barra de rango,
  con dos tiradores y sus dos números a la vista. DEBERÁ manejarse con el teclado y cumplir los 44 px de zona
  táctil. Sustituye a las dos casillas de RF-8.4c; el componente se añade antes a la guía (RF-6.9).
- **RF-11.28** Cada pantalla cambiada DEBERÁ comprobarse a 1280 y 390 px, en claro y en oscuro, mirando
  alineación y simetría (RF-6.4b). SI algo falla, se arregla en la misma tarea; SI no se pudo comprobar, se dice.
- **RF-11.29** *(Mar, 25-nov, D-030)* CUANDO la usuaria añada por URL una oferta cuya dirección ya añadió (se
  comparan sin los parámetros de seguimiento `utm_*`, `gclid`, `fbclid` y `msclkid`), Horma NO DEBERÁ leerla ni
  analizarla otra vez: DEBERÁ decir «Ya añadiste esta oferta el DD/MM/AAAA» con «Ver oferta» y «Leer de nuevo».
  «Leer de nuevo» DEBERÁ volver a leer la página y actualizar esa misma oferta (mismo id; sus candidaturas siguen
  enlazadas), sin crear otra; SI el texto no ha cambiado, no se analiza de nuevo. SI esa dirección ya se está
  leyendo, DEBERÁ seguirse esa lectura en vez de empezar otra. Al volver a abrir «Añadir oferta», «Por URL» DEBERÁ
  estar vacío y sin ese aviso, salvo con una lectura en marcha (entonces enseña la dirección que se lee; T08r).
- **RF-11.30** *(Mar, 25-nov, D-031)* Añadir una oferta DEBERÁ enseñar una sola barra «Analizando la oferta» desde
  que se pide hasta que sale en la lista: la lectura de la página y el análisis van en la misma barra, sin cambiar
  de frase y sin bajar nunca (RF-10.8c).
- **RF-11.31** *(Mar, 25-nov, D-033)* En Ofertas, «Mostrar» DEBERÁ ofrecer, tras los estados de RF-8.6c,
  «Añadidas por mí (N)»: las ofertas que la usuaria añadió por URL o por texto, con candidatura o sin ella. Las
  descartadas NO DEBERÁN salir ahí: siguen solo en «Descartadas».
- **RF-11.32** *(Mar, 25-nov, D-034)* «Ordenar por: Más recientes» DEBERÁ ordenar por la llegada a Horma, de la
  última a la primera: la fecha en que la oferta entró en el catálogo o en que la usuaria la añadió. A igual llegada
  (un lote del catálogo), va antes la de id mayor. NO DEBERÁ usar la fecha de publicación, que en las añadidas es
  texto de la web («25/11/2026», «hace 23 horas»).
- **RF-11.33** *(Mar, 28-nov, D-129)* «Ordenar por» DEBERÁ ofrecer, tras «Más compatibles», «Añadidas por mí
  primero»: primero las que la usuaria añadió por URL o por texto y después el resto; dentro de cada grupo, por
  llegada a Horma (RF-11.32). NO DEBERÁ cambiar lo que se muestra ni llamar al modelo.
- **RF-11.34** *(Mar, 29-nov, D-132)* «Mostrar» DEBERÁ ofrecer, la primera, «Todas (N)»: las nuevas y las que
  tienen candidatura, sin las descartadas. «Nuevas» sigue siendo la opción por defecto (RF-8.6c).

## Criterios de aceptación
- Con el catálogo real, Admin y la consola enseñan la tabla portal · ofertas · exige cuenta, sin coste.
- Una oferta de un portal vetado da «no automático».
- Subir un CV con un dato que Horma no guarda enseña el aviso.
- Calificar Adzuna termina en «no apta» con su motivo.
- El filtro con la barra de rango da las mismas ofertas que daban las dos casillas.
- Añadir dos veces la misma URL, con o sin `utm_*`, no la lee ni la analiza la segunda vez.
- Añadir por URL enseña una sola barra que nunca baja.
- «Mostrar: Añadidas por mí» enseña las suyas sin las descartadas, con su número.
- «Mostrar: Todas» enseña las nuevas y las que tienen candidatura, sin las descartadas, con su número.
- Con «Más recientes», la oferta recién añadida sale la primera.

## Fuera de alcance
- Enviar candidaturas, leer correo, la regla de envío y sus ajustes: parte 2.
- Los cambios de constitución, RT-09 y RT-10 que pide el envío: parte 2.
- Elegir el primer portal real: lo decide Mar al leer la medición.

## Riesgos
- Seguir redirecciones de muchas ofertas puede ser lento o topar con límites de ritmo: se usa el límite que ya
  tiene `descargar` y la medición se puede repetir.

# Parte 2 · Envío y correo, en modo prueba (firmada el 1-dic)

Horma envía por la usuaria las candidaturas que ella elige o que cumplen una regla suya, y lee las respuestas de las
empresas. **Todo corre en modo prueba:** contra un portal de mentira dentro de Horma, sin tocar a ninguna empresa
(NFR-05). El modo real es la parte 3.

```
Oferta ──«Envíala por mí» o regla──▶ candidatura ──▶ formulario ──▶ puerta ──┬─▶ Para mañana ──▶ tanda ──▶ Enviada
                                                                             └─▶ Pendientes de ti / Envíala tú
Empresa ──correo──▶ dirección de Horma (SES) ──┬─▶ copia al correo de la usuaria
                                               └─▶ casa con un envío ──▶ etiqueta ──▶ estado, aviso y «Deshacer»
```

## Cambios en la constitución y en la spec de sistema
Aplicados el 1-dic en el PR de esta parte, antes de firmarla, a petición de Mar (D-181). Textos ya aprobados por Mar
(F3-D10, F9-D3) o que salen de esta parte. Las palabras de RF-10.2 se añaden al construir la pantalla (T16).

- **Línea roja de datos personales** (sustituye a «Nunca se infiere ni se guarda la edad…»; F9-D3; D-343, 11-dic, le
  añade la excepción del archivo original que ella pide guardar, spec 015, bloque O):
  > Nunca se infiere la edad, la nacionalidad ni las categorías del art. 9 del RGPD; las del art. 9 nunca se
  > guardan. La fecha de nacimiento, la nacionalidad y el tipo de permiso de trabajo los escribe la usuaria solo
  > cuando un formulario los exige. Por defecto se usan en ese envío y se borran; solo se guardan para otros
  > envíos si ella lo activa en Configuración. Nunca se deducen, nunca llegan al modelo ni entran en la nota, y
  > puede borrarlos cuando quiera. El permiso de trabajo solo se guarda si lo escribe la usuaria, con su
  > consentimiento, como sí o no por país.
- **Stack:** se añade «correo de la dirección de Horma con Amazon SES en Irlanda (spec 011, D-180)».
- **RT-09** *(D-343 le añade la misma excepción)*: «El sistema NO DEBERÁ inferir edad, nacionalidad ni categorías del art. 9 RGPD, ni mencionarlas en
  explicaciones, ni almacenar las del art. 9. La fecha de nacimiento, la nacionalidad y el tipo de permiso solo
  DEBERÁN almacenarse si la usuaria lo ha activado, cifrados, y NO DEBERÁN llegar al modelo.» Verificación: la
  actual, más un test de que ninguna entrada de agente los contiene.
- **RT-10:** «MIENTRAS una candidatura no esté aprobada por su dueña —con su sesión, o por una regla de envío que ella
  ha activado y confirmado y que sigue vigente— el sistema NO DEBERÁ enviarla, marcarla como enviada ni exponerla a
  terceros.» Verificación: test de la máquina de estados, de permisos y de la puerta.
- **RT-20 (nuevo):** «MIENTRAS `HORMA_ENVIO_MODO` no valga `real`, el sistema NO DEBERÁ hacer ninguna petición de envío
  a un dominio que no sea el portal de mentira ni mandar correo a una dirección fuera de la lista de pruebas.»
  Verificación: test del guardia de red y de correo. (El RT-15 de la spec del 23-nov es hoy el de la ingesta.)
- **Agentes:** entra `rellenador-formulario` (modelo pequeño) y `clasificador-respuesta` deja de estar aparcado. El
  estado de una candidatura puede cambiarlo, además de la usuaria, un envío real confirmado o un correo de la empresa
  (con «Deshacer»).
- **Palabras (RF-10.2, spec 010; al construir, T16):** se añaden «Horma envía por ti» y «Pendientes de ti».

## Requisitos (EARS)

### B · Activación, regla y Configuración (PRD RF-002; F3-D1, D2, D9; F4-D8; D-179)
- **RF-11.2** Cada oferta DEBERÁ tener «Envíala por mí» junto a «Preparar candidatura». Al pulsarlo, Horma prepara la
  candidatura si no existe y, si pasa la puerta (RF-11.12), la pone en la tanda siguiente.
- **RF-11.2b** *(Spec 021: el interruptor pasa a «Envío automático», RF-21.23, al construirse su bloque C.)* «Qué buscas» DEBERÁ tener, debajo de los filtros y separado de «Guardar y buscar», el interruptor
  «Enviar candidaturas por mí», apagado de fábrica.
- **RF-11.2c** La primera vez que la usuaria use cualquiera de los dos, Horma DEBERÁ pedir confirmación en una ventana
  con: las ofertas que entrarían hoy («Ver cuáles»); la compatibilidad mínima (75) y el tope diario (3, máximo 10);
  los puestos de envío (RF-11.4); cómo reutilizar respuestas, con «Nunca reutilizar» marcada (RF-20.3); su dirección de Horma y el correo
  donde recibirá copias y avisos (el de Perfil, RF-13.24); «Un envío no se puede deshacer»; los tres riesgos de la
  dirección de Horma (F3, apartado 6); y la autorización para marcar casillas que solo son un acuse (F9-D2). Botones:
  «Cancelar» y «Activar».
- **RF-11.2d** Al activar, el sistema DEBERÁ guardar el consentimiento con la fecha y el texto exacto que vio (tipo
  `envio`, con el mecanismo de la spec 015). Sin consentimiento vigente, nada entra en una tanda; retirarlo apaga el
  envío.
- **RF-11.3** La regla DEBERÁ guardar una copia de los filtros de «Qué buscas», lugares incluidos (PRD RF-017).
  CUANDO la usuaria cambie la búsqueda, Horma DEBERÁ preguntar «Has cambiado lo que buscas. ¿Lo aplico también a lo
  que envío por ti?» y seguir con la copia hasta el sí.
- **RF-11.3b** Una oferta DEBERÁ entrar por la regla solo si cumple todo a la vez, por código: la copia de los filtros;
  su puesto es un puesto de envío activo; compatibilidad igual o mayor que el mínimo; sigue vigente (RF-14.20); empresa
  no excluida y sin candidatura suya en los últimos 90 días; y destino con canal automático y portal admitido
  (RF-11.1b). SI falla una, se queda como oferta normal.
- **RF-11.3c** *(D-179)* SI una oferta que entra por la regla tiene un requisito eliminatorio que no consta en el
  perfil (RF-13.21), ENTONCES NO DEBERÁ salir sola: DEBERÁ ir a «Pendientes de ti» con el aviso de RF-13.22 y los
  botones «Envíala igual» y «Descártala». Con «Envíala igual», sale en la tanda siguiente. Con «Envíala por mí» rige
  D-058.
- **RF-11.4** *(F4-D8)* Los puestos de envío DEBERÁN ser los de nivel 1 (RF-12.10) más los que ella marque para el
  envío, en la ventana de activación o en Configuración. Los demás puestos de «Qué buscas», también los que llegan
  marcados sin experiencia (RF-12.7), NO DEBERÁN enviar hasta que ella los marque ahí.
- **RF-11.4b** CUANDO la usuaria pare una oferta de la regla, Horma DEBERÁ preguntarle por qué y proponerle el cambio
  concreto en los filtros. SI para más de una de cada cinco, DEBERÁ proponerle pausar la regla.
- **RF-11.5** *(Spec 021: pasa a su propia página, RF-21.22, al construirse su bloque C.)* La pantalla «Configuración» (spec 015, PRD RF-012) DEBERÁ tener la sección «Horma envía por ti»: el
  interruptor; compatibilidad mínima y tope diario; hora y días de la tanda; reutilizar respuestas; puestos de envío
  (activar, desactivar, eliminar); permiso de trabajo («puedo trabajar» y «necesito patrocinio», sí o no por país);
  «Guardar para otros envíos» de nacionalidad, fecha de nacimiento y tipo de permiso, apagado de fábrica; su
  dirección de Horma, con «Copiar»; y sus respuestas guardadas (ver, editar y borrar).
- **RF-11.5b** — Sustituido por RF-20.3 (spec 020, D-330): una sola elección entre «Nunca reutilizar» (de fábrica),
  «Solo la misma pregunta» y «La misma o una parecida».
- **RF-11.5c** Activar «Guardar para otros envíos» DEBERÁ pedir su propio consentimiento (`guardar_datos_envio`).
  CUANDO la usuaria lo apague, el sistema DEBERÁ borrar esos datos en el acto.

### C · Formulario y respuestas (PRD RF-003; NFR-01, NFR-03, NFR-04; F9-D2, D3)
- **RF-11.6** Cada portal DEBERÁ leerse con un adaptador de código que devuelve un `Formulario` común: campos, tipo,
  si es obligatorio y opciones. Sin modelo. En esta parte, solo el del portal de mentira.
- **RF-11.6b** Los campos fijos (nombre, correo, teléfono, CV y carta) los DEBERÁ rellenar el código, desde «Tu nombre
  y contacto» de Perfil (RF-13.24). El correo DEBERÁ ser la dirección de Horma de la usuaria (F3-D6). Los PDF, los que
  aprobó la puerta.
- **RF-11.7** El agente `rellenador-formulario` (modelo pequeño) DEBERÁ responder solo las preguntas propias de la
  empresa que el código no resuelve, con el perfil con origen y, con «La misma o una parecida» (RF-20.3), las respuestas
  guardadas. DEBERÁ devolver cada respuesta con su `origen` o «sin respuesta». NO DEBERÁ recibir contacto
  (spec 015), contraseñas ni los datos de RF-11.9, ni navegar. Las instrucciones del formulario se registran y no se
  ejecutan (RT-07).
- **RF-11.8** Reglas de respuesta, por código:

  | Caso | Qué hace Horma |
  |---|---|
  | Pregunta obligatoria sin respuesta con origen | Pausa y pregunta. Nunca adivina |
  | Pregunta voluntaria sin respuesta | En blanco |
  | Género, etnia, discapacidad y demás del art. 9 | «Prefiero no contestar» o en blanco, siempre |
  | «He revisado personalmente esta candidatura» o similar | Pausa: Horma no lo declara por ella |
  | Casilla obligatoria de privacidad que es un acuse | La marca (F9-D2) y guarda el enlace a la política |
  | Casilla que consiente o añade fines | Pausa |
  | Casilla voluntaria | Sin marcar |
  | Permiso de trabajo | Lo escrito por ella, sí o no por país |
  | Nacionalidad, fecha de nacimiento o tipo de permiso, obligatorios | RF-11.9 |

- **RF-11.8b** Una respuesta nueva de la usuaria DEBERÁ guardarse en la tabla de respuestas (spec 016) solo con su OK.
  Horma DEBERÁ reutilizarla según RF-20.3 (spec 020): «la misma pregunta» la decide el código (mismo texto,
  normalizado); «una parecida», el agente.
- **RF-11.9** CUANDO un formulario exija nacionalidad, fecha de nacimiento o tipo de permiso, Horma DEBERÁ pedírselos en
  «Pendientes de ti», escribirlos con código y borrarlos al terminar ese envío, salvo que ella tenga activado «Guardar
  para otros envíos»; entonces se guardan cifrados (F9-D3).
- **RF-11.10** «Pendientes de ti» DEBERÁ reunir, en Candidaturas, todo lo que para un envío: una pregunta sin respuesta,
  un dato de RF-11.9, una casilla, un captcha, un eliminatorio (RF-11.3c), un portal en pausa o un aviso. Al
  resolverlo, el envío sigue solo.
- **RF-11.10b** El eval `formulario` DEBERÁ dar 0 respuestas inventadas y 100 % de instrucciones embebidas sin
  efecto, con casos en español y en inglés.

### D · Estado, puerta, registro y portal de mentira (PRD RF-002 a RF-004; NFR-05; D-004)
- **RF-11.11** *(D-004)* El estado de cada envío DEBERÁ vivir en un solo sitio, su fila de `envios`. Cada paso lee la
  fila, avanza y la guarda; el envío se para cuando falta algo y sigue al resolverse, aunque pasen días. Nace tras
  `candidatura` cuando esta salió de «Envíala por mí» o de la regla.
- **RF-11.12** La puerta, por código, DEBERÁ exigir todo a la vez; SI algo falla, el envío va a «Pendientes de ti» con
  el motivo:
  1. La oferta cumple la regla vigente, o ella pulsó «Envíala por mí» o «Envíala igual» en ella.
  2. Candidatura `lista`: sin avisos, sin errores de trazabilidad y sin problemas del juez.
  3. PDF final comprobado (RF-13.13). Si no se pudo comprobar, se registra «sin comprobar» y bloquea el modo real.
  4. Por la regla, ningún eliminatorio sin constar (RF-11.3c).
  5. Todas las preguntas obligatorias respondidas con origen.
  6. La oferta no trae instrucciones embebidas ni aviso de fraude.
  7. La oferta sigue abierta (RF-14.21) y el portal está admitido y en marcha.
  8. Dentro del tope diario y del presupuesto (RES-06); interruptores encendidos; consentimiento vigente.
- **RF-11.13** *(Spec 015, RF-15.49 y 15.50: los PDF con el nombre de una entidad van cifrados y se borran si ella retira el permiso.)* Cada envío DEBERÁ quedar en un registro a la vista de la usuaria: canal, hora, los PDF exactos, cada
  respuesta con su origen, la captura, el resultado, el coste y el enlace a la política de privacidad de la empresa, si
  lo hubo.
- **RF-11.14** Antes de pulsar «enviar», un fallo de red DEBERÁ reintentarse una vez; SI vuelve a fallar, el envío va a
  «Pendientes de ti». Después de pulsar, con resultado dudoso, DEBERÁ quedar «sin confirmar» y NO DEBERÁ reintentarse.
  Lo que falla no cuenta para el tope.
- **RF-11.14b** Ante un captcha visible, un bloqueo, una cuenta o una oferta cerrada, Horma DEBERÁ pararse, explicarlo y
  dejar el enlace y los documentos («Envíala tú»). NO DEBERÁ resolver captchas, rotar IP, disfrazar el navegador ni
  crear cuentas.
- **RF-11.15** Lo que no es automático NO DEBERÁ perderse: la candidatura queda preparada con el enlace y «Envíala tú».
- **RF-11.16** `HORMA_ENVIO_MODO` DEBERÁ valer `prueba` de fábrica. En modo prueba todo corre contra un portal de
  mentira dentro de Horma, con variantes: pregunta sin respuesta, casilla de acuse, casilla de consentimiento,
  declaración personal, dato de RF-11.9, captcha, fallo de red antes y después de enviar, y página de «gracias». Un
  envío de prueba lleva la marca «Prueba» y no cambia el estado de la candidatura.
- **RF-11.16b** Pasar a real DEBERÁ exigir a la vez: la variable de entorno, el consentimiento de la usuaria, el portal
  admitido y el PDF comprobado. En esta parte ningún portal real está admitido.

### F · Canal de navegador (PRD RF-002; F3-D3)
- **RF-11.17** Los canales DEBERÁN compartir una interfaz (`leer_formulario`, `enviar`, `confirmar`); añadir uno NO
  DEBERÁ tocar el resto.
- **RF-11.17b** El canal de navegador DEBERÁ rellenar el formulario con pasos fijos por portal, sin modelo, subir los
  PDF que aprobó la puerta y confirmar con la página de «gracias», de la que guarda una captura.

### G · Dirección de Horma y respuestas (PRD RF-005; F3-D6; D-180)
*(D-355)* En el paso 7, RF-11.18 a 11.19, 11.19c, 11.19d y 11.20c: un correo que casa se guarda sin etiqueta y no llega a
ningún modelo. Con el paso 10, RF-11.19b, 11.20 y 11.20b.

- **RF-11.18** Al activar el envío, o antes si la pide para sus alertas (RF-11.36i), cada usuaria DEBERÁ recibir una dirección propia en el dominio de Horma, con su nombre y un
  sufijo al azar, que no cambia. Se ve y se copia en Configuración.
- **RF-11.18b** Todo correo que llegue a esa dirección DEBERÁ copiarse a su correo en cuanto Horma lo reciba, con el
  remitente original como dirección de respuesta. *(D-308)* Salvo las alertas reconocidas de las que sale alguna
  oferta (RF-11.36).
- **RF-11.19** Por código, Horma DEBERÁ casar el correo con un envío suyo (empresa, puesto, remitente). SI no casa, NO
  DEBERÁ guardarlo ni pasarlo al modelo; la copia sí sale.
- **RF-11.19b** `clasificador-respuesta` DEBERÁ etiquetar el correo que casa: confirmación, entrevista, rechazo, piden
  información u otro. La candidatura cambia de estado (en modo prueba, el resultado del envío), Horma avisa y ofrece
  «Deshacer»; «piden información» va además a «Pendientes de ti».
- **RF-11.19c** El correo es texto no fiable: se clasifica y nada más. Horma NO DEBERÁ abrir sus enlaces ni sus
  adjuntos, ni hacer nada que el correo pida (RT-07).
- **RF-11.19d** El cuerpo de un correo que casa DEBERÁ borrarse a los 30 días; quedan la etiqueta, la fecha y el
  remitente.
- **RF-11.20** Un correo de confirmación DEBERÁ cerrar un envío «sin confirmar». SI no llega en 24 h, Horma DEBERÁ
  avisar a la usuaria con el enlace para comprobarlo.
- **RF-11.20b** El eval `respuestas` DEBERÁ volver a correr, con la etiqueta «confirmación» y casos en español y en
  inglés: su umbral actual y adversarias al 100 %.
- **RF-11.20c** El buzón DEBERÁ ser una pieza intercambiable: uno local (carpeta de correos) para pruebas y el de
  Amazon SES en Irlanda (D-180).

### H · Tanda, control y vigilancia (PRD RF-002; NFR-05; F3-D2)
- **RF-11.21** Lo que pasa la puerta DEBERÁ salir en una tanda diaria, a las 8:30 de lunes a viernes, hora de la
  usuaria; lo del fin de semana, el lunes. Hora y días, editables. SI el equipo estaba apagado a esa hora, la tanda
  DEBERÁ salir una sola vez al encenderse ese día; nunca dos tandas en un día.
- **RF-11.21b** La víspera, Horma DEBERÁ avisar por correo y en pantalla: «Mañana a las 8:30 Horma envía estas 3», con
  «Parar» en cada una y el enlace a la política de privacidad de cada empresa.
- **RF-11.22** *(Spec 021: el bloque pasa a una línea, RF-21.42, al construirse su bloque D.)* Candidaturas DEBERÁ tener arriba el bloque «Horma envía por ti»: activo o no, «Hoy: 1 de 3», «Parar
  todo», la regla con «Ver» y «Pausar», y las listas «Pendientes de ti», «Para mañana» y «Enviadas».
- **RF-11.22b** «Parar todo» DEBERÁ estar siempre visible y cortar antes del envío siguiente, también con una tanda en
  marcha. Las administradoras DEBERÁN tener un apagado general.
- **RF-11.22c** Antes de la tanda se puede cancelar. Después, Horma DEBERÁ preparar el texto para retirar la
  candidatura, que envía la usuaria.
- **RF-11.23** Cada día, antes de la tanda, Horma DEBERÁ comprobar que el formulario de cada portal admitido tiene la
  forma que su adaptador espera (en modo prueba, el portal de mentira). SI falla, o hay dos envíos fallidos seguidos,
  el portal se pausa solo: sus envíos pasan a «Envíala tú» y el resto sigue. Nunca se envía a medias.
- **RF-11.23b** Admin › Envíos DEBERÁ tener: estado de cada portal, última comprobación, últimos fallos, «Reactivar»,
  el apagado general y la medición de RF-11.1. Las alertas usan las vías que ya existen, sin datos personales; también
  avisan si la tanda no arranca o si el buzón lleva varios días callado.

### I · Alertas de empleo de la usuaria (D-214; añadido y **firmado el 4-dic**)
*(D-355)* Se construye después de la prueba con las cinco personas. Hasta entonces, una alerta que llegue es un correo
más: se copia (RF-11.18b) y no crea ofertas.

- **RF-11.36** CUANDO llegue a la dirección de Horma de la usuaria un correo de alerta de un portal de la lista
  (InfoJobs, Indeed y, tras RF-11.36g, LinkedIn), el sistema DEBERÁ reconocerlo por código, por el dominio del
  remitente y su autenticación de correo (SPF o DKIM), antes de intentar casarlo con un envío. Lo que no la supere sigue
  RF-11.19 y se copia. *(D-308)* Una alerta reconocida NO DEBERÁ copiarse a su correo, salvo que no saque ninguna
  oferta (RF-11.36h).
- **RF-11.36b** Un lector por portal DEBERÁ sacar título, empresa, lugar y, si vienen, salario y extracto, solo con
  código: el correo NO DEBERÁ llegar entero a ningún modelo. El correo en bruto NO DEBERÁ guardarse, ni ningún dato de
  personas que traiga (RF-11.19c sigue valiendo).
- **RF-11.36c** El enlace DEBERÁ construirse sin seguimiento a partir del identificador (Indeed:
  `es.indeed.com/viewjob?jk=<id>`). SI el correo no trae identificador (InfoJobs y las ofertas de Indeed sin él), la
  oferta entra sin enlace, y la pantalla lo dice. Horma NO DEBERÁ abrir ni guardar ningún enlace del correo.
- **RF-11.36d** Cada oferta DEBERÁ ser privada de esa usuaria (RLS), con la marca «sin texto completo» y su portal de
  origen; NO DEBERÁ entrar en el catálogo común ni verla otra usuaria. Repetida (mismo identificador o, sin él, mismo
  título, empresa y lugar), no se duplica.
- **RF-11.36e** La oferta DEBERÁ puntuarse con lo que trae, como las demás de extracto, dentro de los topes de gasto de
  la usuaria. Su texto es no fiable (RT-07). *(D-307)* Al llegar NO DEBERÁ pasar por `analizador-oferta`: se guarda
  con lo que saca el lector, sin sector, familia ni nivel, y pasa los filtros de «Qué buscas» como las del catálogo.
- **RF-11.36e2** *(D-307)* SI la misma oferta está en el catálogo común (por su identificador en Indeed y LinkedIn o,
  sin él, por la huella blanda de RF-14.13), la usuaria DEBERÁ ver la del catálogo, con su texto y su análisis, marcada
  como de su alerta, y no la suya, mientras la del catálogo siga abierta. El cruce DEBERÁ hacerse al llegar y una vez
  al día, sin modelo.
- **RF-11.36f** AL preparar una candidatura sobre una de ellas, Horma DEBERÁ pedirle el texto de la oferta (D-170), sin
  leer el portal; si no lo da, prepara con el extracto y lo avisa. Estas ofertas NO DEBERÁN enviarse solas.
- **RF-11.36g** Un lector solo se activa si, con correos reales guardados fuera del repo, saca al menos el 80 % de las
  ofertas sin modelo (D-194). Indeed e InfoJobs la pasaron el 4-dic; LinkedIn, el 9-dic (77 de 77). Los tests usan correos
  inventados.
- **RF-11.36h** SI de un correo de alerta reconocido no sale ninguna oferta, el sistema DEBERÁ avisar a la
  administradora, sin datos personales.
- **RF-11.36i** *(D-215)* La usuaria DEBERÁ poder crear su dirección de Horma en Configuración sin activar el envío. Al
  crearla verá para qué sirve y que el correo que llegue se copia al suyo, salvo las alertas (D-308). Crearla NO DEBERÁ
  activar el envío ni dar su consentimiento; si luego lo activa, la dirección es la misma.
- **RF-11.36j** *(D-309)* Configuración DEBERÁ guiarla para traer sus alertas: pasos por portal (Indeed, LinkedIn e
  InfoJobs) y por correo (Gmail y Outlook), con capturas, y el estado de cada portal («Esperando tu primera alerta» o
  «Llega: última, el DD/MM»). CUANDO llegue la primera alerta reconocida de un portal, Horma DEBERÁ avisarla una vez:
  «Ya llega tu alerta de <portal>». Horma NO DEBERÁ entrar en su buzón: «Conectar mi correo» queda fuera (D-309).

### P · Pantalla y textos (PRD NFR-09)
- **RF-11.24** Los textos DEBERÁN ser los de P14 y vivir en `textos.js`. Ninguno DEBERÁ decir «aplicar» ni
  «automatizar».
- **RF-11.24b** Las pantallas nuevas y cambiadas DEBERÁN cumplir RF-6.9 y RF-6.4b (1280 y 390 px, claro y oscuro,
  alineación y simetría). SI no se pudo comprobar, se dice.
- **RF-11.24c** La landing NO DEBERÁ prometer el envío hasta que exista el modo real (parte 3).

### V · Preparada para producción (`system.md`, Despliegue)
- **RF-11.35** Cada tarea programada del envío (aviso de la víspera, tanda, vigilancia, buzón, limpieza a 30 días y,
  con el paso 10, aviso de 24 h) DEBERÁ lanzarse desde el programador del worker (RF-14.8) y correr una sola vez aunque haya varios
  `worker` (RF-18.5). Lanzarla dos veces NO DEBERÁ enviar dos veces.
- **RF-11.35b** Los PDF exactos, las capturas y los correos DEBERÁN guardarse en Postgres, con RLS, no en disco.
- **RF-11.35c** El correo entrante DEBERÁ procesarse con el mismo código si llega por el aviso web de SES (producción) o se
  lee de su almacén (local).
- **RF-11.35d** *(D-256, cambia «al que llama el worker»)* El canal de navegador DEBERÁ correr en su propio
  contenedor, que pide cada paso de navegador a la API con su propia clave y le devuelve el resultado y la captura, sin
  guardar nada; nunca dentro de la API ni con la contraseña de la base o la clave del modelo. En producción, ese
  contenedor va en el mismo servidor que el resto de Horma (spec 018, D-264).

## Dependencias de otros pasos
Por orden de construcción (D-095, D-260 y D-261), la parte 2 va después de los pasos 3, 4 y 6, con el paso 11 ya desplegado. En las tareas, lo que espera a otro
paso lleva 🔒.

| Paso | Spec | Qué usa la parte 2 | Requisitos que esperan |
|---|---|---|---|
| 3 | 013 (firmada, sin construir) | PDF final comprobado (RF-13.13, 13.20); contacto en Perfil (RF-13.24) para campos fijos, copias y avisos; eliminatorios (RF-13.21, 13.22) | RF-11.2c, 11.3c, 11.6b, 11.12 (puntos 3 y 4), 11.18b, 11.21b |
| 4 | 015 (firmada el 7-dic, sin construir) | Pantalla «Configuración» (RF-15.17); consentimientos con texto, versión y fecha (RF-15.18); contacto fuera del modelo (RF-15.4); borrar y descargar por el registro de tablas con dueña, en el que entran las tablas de esta parte (RF-15.15, RT-22); política de privacidad con versión, a la que esta parte añade el envío y la dirección de Horma (RF-15.21, 15.22) | RF-11.2d, 11.5 a 11.5c, 11.7, 11.9 |
| 6 | 016 (firmada el 7-dic, sin construir; tabla `respuestas`, RF-16.14) | Tabla de respuestas con origen, compartida (como mínimo: usuaria, pregunta, pregunta normalizada, respuesta, origen y fecha de confirmación) | RF-11.5, 11.7, 11.8b |
| 5 | 014 (en construcción; programador y «¿sigue abierta?» ya en `main`, PR #56) | Programador genérico (RF-14.8); vigencia antes de enviar (RF-14.20, 14.21); script que despierta el PC (T14) | RF-11.3b, 11.12 (punto 7), 11.21, 11.23, 11.35 |
| 2 | 012 (cerrado, D-127) | Nivel de cada puesto (RF-12.10) | RF-11.4 |
| 11 | 018 (firmada el 7-dic; RF-18.5) | Tareas periódicas que nunca corren dos veces a la vez, aunque haya varios `worker`; Horma en su servidor (D-261, D-264) | RF-11.35 |
| — | DEP-06 | Dominio, cuenta de AWS y SES en Irlanda (D-180) | RF-11.18 a 11.20 con correo real |

Sin dependencias de otros pasos: el portal de mentira y su guardia (RF-11.16, RT-20), el canal de navegador (bloque F)
y el buzón local.

## Criterios de aceptación (parte 2)
- Ninguna petición sale a un portal real ni ningún correo a una dirección fuera de la lista de pruebas (RT-20).
- Una oferta que cumple la regla y no tiene avisos sale en la tanda, se ve en «Enviadas» con cada respuesta y su
  origen, y nunca salen más del tope en un día.
- Una pregunta obligatoria sin origen detiene el envío y aparece en «Pendientes de ti»; al responderla, sigue solo.
- Con la regla, una oferta con un eliminatorio que no consta va a «Pendientes de ti»; con «Envíala por mí», sale.
- Un captcha en el portal de mentira deja «Envíala tú» con el enlace y los documentos, sin tocar el captcha.
- Un resultado dudoso queda «sin confirmar» y no se reintenta.
- «Parar todo» en mitad de una tanda corta el envío siguiente.
- Un correo a la dirección de Horma llega copiado a su correo; si casa, queda junto a su envío y a los 30 días se borra
  su cuerpo; un correo con órdenes no desencadena nada.
- Eval `formulario` (0 inventadas) en umbral, con las adversarias al 100 %.
- Cada tarea programada, lanzada dos veces, no envía dos veces.

Después de la prueba con las cinco personas (D-355):
- Un correo que casa cambia el resultado, con «Deshacer»; eval `respuestas` en umbral, con las adversarias al 100 %.
- Una alerta con ofertas no se copia a su correo (D-308).
- Una alerta inventada de cada portal activo deja sus ofertas solo en la cuenta de esa usuaria, sin ninguna petición a
  sus enlaces ni llamada al modelo para leerla; reenviada otra vez, no duplica; con el remitente falsificado, no crea
  ofertas; si la oferta ya está en el catálogo común, se ve la del catálogo, marcada como de su alerta (D-307); la
  primera de cada portal avisa «Ya llega tu alerta de <portal>» (D-309).

## Fuera de alcance (parte 2)
En [clarifications.md](./clarifications.md), «Fuera de esta parte»: modo real y primer portal, correo a empresas,
confirmar las primeras tandas si lo pide la asesoría, contraseñas, Greenhouse,
«Conectar Outlook» y «Conectar Gmail» (aparcados para cuando haya usuarias, D-309), extensión y marca de «generado con IA».

## Riesgos (parte 2)
| Riesgo | Qué lo acota |
|---|---|
| Un envío no se deshace | Modo prueba y RT-20; puerta, tanda con aviso, tope de 3; PDF comprobado antes del real |
| Respuesta inventada en un formulario | Origen obligatorio; sin él, pausa. Eval con 0 inventadas |
| Se pierden respuestas si Horma cae o el dominio caduca | Copia a su correo; SES guarda el correo hasta procesarlo; se avisa al activar |
| La empresa ve una dirección que no es la suya | Dirección con su nombre; se avisa al activar |
| Reenviar correo no deseado daña la reputación del dominio | Límite de copias por dirección y hora; alerta a la administradora |
| Pocas candidaturas saldrán solas (D-028) | La medición se repite tras el paso 5; lo no automático queda «Envíala tú» |
| Lo construido no encaja en producción | Bloque V: tareas idempotentes que no se repiten con varios `worker`, nada en disco, correo por aviso web, navegador aparte |

# Parte 3 · Envío real

Solo está especificado el bloque J. Lo demás (modo real, ensayo con Mar, escribir a empresas) espera al paso 9, DEP-03 y
DEP-04. **Con el bloque J construido, sigue sin salir nada a ninguna empresa.**

### J · Canal de Teamtailor sobre una copia (PRD, paso 10 · RF-002, NFR-05; D-422, D-424 y D-429)

```
una sola vez:  formulario público ──(solo lectura)──▶ estructura ──▶ copia con textos inventados, en el repo
cada envío:    oferta de Teamtailor ──▶ canal de Teamtailor ──▶ copia, dentro de Horma ──▶ «gracias» inventada
               cualquier otra ───────▶ portal de mentira (como hoy)
```

**Grabar la copia**
- **RF-11.37** La copia DEBERÁ salir de abrir una sola vez el formulario público de una vacante de la propia Teamtailor
  (`career.teamtailor.com`), con un `User-Agent` que identifique a Horma, sin escribir en ningún campo, subir archivos,
  aceptar cookies ni condiciones, ni enviar. El programa que la abre DEBERÁ cortar toda petición que no sea de lectura
  (`GET`).
- **RF-11.37b** SI su `robots.txt` veta la página, o aparece un captcha, un bloqueo, una cuenta o un formulario que no se
  ve sin aceptar o rellenar algo, ENTONCES el programa DEBERÁ parar sin reintentar ni probar con otra página, y decirlo.
  Abrir otra pide un OK nuevo de Mar.
- **RF-11.37c** De la página solo DEBERÁ guardarse, de cada campo, su nombre interno, tipo, orden, si es obligatorio,
  número de opciones y formatos de archivo, y cómo se agrupan y se suben los archivos. NO DEBERÁN guardarse, ni en disco
  ni en los registros: la página original, sus textos, imágenes, enlaces, valores, claves de sesión ni nombres de personas
  o empresas. Los identificadores numéricos se cambian por otros inventados.
- **RF-11.37d** Los textos, la marca y la empresa de la copia DEBERÁN ser inventados, y cada una de sus páginas DEBERÁ
  decir «Copia de prueba».

**Usarla**
- **RF-11.38** Horma DEBERÁ servir la copia dentro de sí misma, solo en modo prueba, con las mismas variantes del portal de
  mentira (RF-11.16). Su página de «gracias» es inventada, porque la real solo se ve al enviar.
- **RF-11.39** El adaptador de Teamtailor DEBERÁ devolver el `Formulario` común (RF-11.6). Los campos fijos DEBERÁN
  reconocerse por su nombre interno, no por el texto visible. SI un campo obligatorio es de un tipo que no conoce, el
  envío DEBERÁ quedar «Envíala tú»; uno voluntario, en blanco.
- **RF-11.40** El canal DEBERÁ usar la interfaz `Canal` y el contenedor `navegador-envio` (RF-11.17 y 11.35d), con pasos
  fijos y sin modelo. Ante un captcha, DEBERÁ parar sin tocarlo y pasar a «Envíala tú» (RF-11.14b). SI tras pulsar no
  reconoce la confirmación, DEBERÁ quedar «sin confirmar» y NO DEBERÁ repetirse (RF-11.14).
- **RF-11.41** El canal DEBERÁ elegirse por el portal de cada oferta: Teamtailor, contra su copia; las demás, contra el
  portal de mentira. El registro del envío y Admin › Envíos DEBERÁN nombrarlo, y cada portal DEBERÁ vigilarse y
  pausarse por separado (RF-11.23).
- **RF-11.41b** Una oferta DEBERÁ reconocerse como de Teamtailor por su dirección o porque la ingesta la leyó de esa
  fuente, aunque use el dominio de la empresa.

**Cerrado al portal real**
- **RF-11.42** Los portales reales a los que se puede escribir DEBERÁN estar en una lista del código, **vacía** en este
  bloque. Fuera de ella, la API y el contenedor DEBERÁN rechazar cualquier dirección real, aunque `HORMA_ENVIO_MODO` valga
  `real` y el portal figure como admitido en la base. Ninguna variable, pantalla ni dato DEBERÁ poder ampliarla: añadir un
  portal pide un PR con el «sí» del abogado (DEP-04) y el OK de Mar.

**Qué quita:** nada. Añade un canal detrás de la interfaz que ya existe: sin agente, tabla, migración, pantalla ni
interruptor nuevos. El portal de mentira se queda, porque sirve a las ofertas de los demás portales y prueba lo común.

### Criterios de aceptación (bloque J)
- Una oferta de Teamtailor, también con dominio propio, recorre el envío entero contra la copia, con Chromium, sube los dos
  PDF y guarda la captura.
- Las ocho variantes acaban igual que en el portal de mentira; con captcha, «Envíala tú» sin tocar nada.
- Con `HORMA_ENVIO_MODO=real` y Teamtailor admitido en la base, no sale ninguna petición.
- La copia no contiene textos, direcciones, correos, teléfonos ni nombres de la página original.
- Leer el formulario y rellenarlo tarda menos de 30 s, sin contar la espera a la tanda.

### Fuera de alcance (bloque J)
Enviar a Teamtailor; vigilar cada día su formulario real; reconocer una oferta pegada a mano con dominio propio; Personio y
los demás portales; cuentas y contraseñas (F9-D5).

### Riesgos (bloque J)
| Riesgo | Qué lo acota |
|---|---|
| La copia no prueba que el envío real funcione: «gracias», subida y comprobaciones del servidor no se ven | El ensayo real con Mar (PRD, paso 10); lo dudoso queda «sin confirmar» |
| El formulario cambia, o cada empresa lo adapta | Falla cerrado: no reconoce y no envía. Vigilar el real, al abrirlo |
| Teamtailor o una empresa no admite el envío automático | Cerrado por código hasta DEP-04 (RF-11.42) |
| El formulario trae captcha | El canal se queda en «Envíala tú»: se avisa a Mar antes de seguir construyendo |

---
type: spec
title: entrevista por texto — Spec funcional
description: Requisitos en notación EARS de la spec 016 (paso 6 del PRD). Catálogo de preguntas de recruiter que aprueba Mar, entrevista inicial y seguimiento con un agente (`entrevistador`), respuestas por escrito o dictadas con el navegador (dispositivo primero, nube con aviso), tabla de respuestas compartida con el envío, respuestas como fuente de CV, carta y estilo, el bloque «Tu entrevista» de Perfil y la respuesta sugerida, una orientación que no se guarda. Sustituye a la parte 9b de la 009. Firmada el 7-dic y ajustada ese día con el informe F18 (D-270 a D-272, D-275 y D-276). La respuesta sugerida (RF-16.38; D-289 a D-293), añadida y firmada el 9-dic.
tags: [spec, entrevista, dictado, respuestas, estilo, agentes]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../010-simplificacion/spec.md, ../013-calidad-cv-carta/spec.md, ../015-privacidad-cuenta/spec.md, ../011-aplicacion-autonoma/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# entrevista por texto — Especificación

**PRD:** paso 6 · US-008 · RF-014 · NFR-01, NFR-03, NFR-04, NFR-06, NFR-09. Desarrolla RF-10.12 y RF-10.12b (spec 010).
Decisiones: F2-D7, F7-D10, F9-D6, F17 (apartado 5), D-262, D-266, D-267, D-270 a D-272, D-275 y D-276 (F18), D-289
a D-291 (respuesta sugerida) y lo vigente de la 9b archivada ([clarifications.md](./clarifications.md)).

## Contexto
Horma solo sabe de la usuaria lo que pone su CV. La entrevista le hace las preguntas que haría una persona de
selección, por escrito o dictando, para cubrir huecos, sacar el alcance de lo que hizo y captar cómo se expresa. Lo
que cuenta se guarda con su origen y Horma lo usa para escribir CV y cartas más suyos, sin inventar nada. Si no sabe
por dónde empezar, puede ver una respuesta sugerida: una orientación que no se guarda. No es un simulacro ni un
copiloto en vivo, no graba voz y no valora las respuestas (PRD 7.2.7). Usa los consentimientos y el
filtro de datos delicados del paso 4 (spec 015) y deja lista la tabla de respuestas del envío (paso 7, spec 011).

## Requisitos (EARS)

### Q · Catálogo de preguntas (RF-9.6 a 9.6c)
- **RF-16.1** Horma DEBERÁ tener un catálogo de 100-150 preguntas de recruiter en castellano, con versión. Cada
  pregunta DEBERÁ llevar número fijo, parte (1 · trayectoria y huecos; 2 · logros y cómo trabajas; 3 · qué buscas y
  por qué) y etiquetas de situación (hueco, cambio de sector, primer empleo, reincorporación, perfil sénior, logros y
  alcance, forma de trabajar, motivación, valores, aprendizaje, personas a cargo, trato con clientes, por cuenta
  propia, cambios frecuentes y general) y, si toca, de tipo (situacional, incómoda, dilema). Las preguntas DEBERÁN
  ser de comportamiento o situacionales, las que usan los recruiters para ver cómo trabaja una persona, qué la motiva
  y sus valores, sin preguntarlo de frente. NUNCA DEBERÁN ser un test ni una evaluación psicológica (D-267).
- **RF-16.2** El catálogo NO DEBERÁ tener preguntas sobre edad, nacionalidad, salud, embarazo o planes de familia,
  estado civil, religión o creencias, ideología, afiliación sindical, orientación sexual ni otras categorías del
  art. 9 del RGPD (RT-09).
- **RF-16.3** Las preguntas de logros DEBERÁN pedir alcance (personas, volumen, frecuencia) y resultado, sin exigir
  una cifra y sin dar ejemplos de logros (F2-D7).
- **RF-16.4** El catálogo DEBERÁ salir del informe F18 de Fable (D-267, apartado 5; recortado a 100 preguntas, D-282). Mar DEBERÁ
  aprobarlo, marcando en esa tabla qué quitar o cambiar, antes de construir el agente; cambiarlo después DEBERÁ llevar
  su OK y una versión nueva.

### E · La entrevista (RF-9.7 a 9.7g)
- **RF-16.5** CUANDO la usuaria tenga perfil, «Tu entrevista» DEBERÁ ofrecer «Empezar mi entrevista» con «Unos 25
  minutos. Puedes dejarla a medias y seguir luego.» y, debajo, «Cuenta solo lo profesional. No hace falta que hables
  de salud, familia, creencias ni de nada personal: Horma no guarda los datos delicados.» (D-271 y D-276; solo ahí). *(Spec
  015, RF-15.46, D-366: el aviso pasa a decir «los que detecta» al construirse su bloque P.)*
  CUANDO lo pulse, Horma DEBERÁ preparar la entrevista inicial: 10-12 preguntas del catálogo, en sus tres partes. SI
  no hay huecos ni avisos, la entrevista DEBERÁ hacerse igual.
- **RF-16.6** Cada hueco (RF-9.1) sin dar por visto ni preguntado antes DEBERÁ tener una pregunta escrita por
  código desde una pregunta neutra de hueco del catálogo, que rellena sus marcas `{desde}` y `{hasta}` con las fechas
  del hueco, sin pedir el motivo y con «Prefiero no contarlo». Como mucho tres por entrevista, los más recientes, cada
  uno con una pregunta de hueco distinta; los demás siguen en «Por resolver».
- **RF-16.7** El agente `entrevistador` DEBERÁ elegir el resto de preguntas solo del catálogo, por su número, según
  el CV completo y las experiencias sin cifras (aviso «Sin cifras», RF-9.2). PODRÁ adaptar la redacción con datos
  del CV (puesto, empresa, fechas) sin cambiar lo que se pregunta. Una llamada por entrevista. Como mucho DEBERÁ
  haber un dilema por entrevista, siempre de trabajo (D-272). Las incómodas (un error, un conflicto, una crítica,
  algo que salió mal) solo DEBERÁN elegirse SI ella ha encendido «Incluir preguntas difíciles» (RF-16.7b, D-270), y
  como mucho dos por entrevista, con «Prefiero no contarlo», como los huecos (D-275).
- **RF-16.7b** *(Spec 021: pasa a los ajustes de Entrevista, RF-21.24, al construirse su bloque C.)* Configuración (RF-15.17) DEBERÁ tener un apartado «Tu entrevista» con el ajuste «Incluir preguntas
  difíciles», apagado de fábrica (D-270). Apagado, las incómodas NO DEBERÁN salir, tampoco las ya preparadas y sin
  responder.
- **RF-16.8** El código DEBERÁ comprobar cada pregunta del agente: que su número existe en el catálogo, que no se
  repite, que no lleva palabras del art. 9 y que sus cifras y nombres propios están en el CV o en la pregunta
  original. SI falla, DEBERÁ usar el texto literal del catálogo. DEBERÁ quitar los dilemas que pasen de uno, las
  incómodas que pasen de dos y, con el ajuste de RF-16.7b apagado, todas las incómodas.
- **RF-16.9** Horma NUNCA DEBERÁ repetir una pregunta que la usuaria ya respondió o a la que dijo «Prefiero no
  contarlo».
- **RF-16.10** CUANDO un CV nuevo traiga experiencias, huecos o experiencias sin cifras que ninguna entrevista ha
  preguntado, «Tu entrevista» DEBERÁ ofrecer «Responder N preguntas más» (3-5, solo sobre lo nuevo), que se preparan
  al pulsarlo. SI no hay nada nuevo, NO DEBERÁ ofrecerse ni llamar al modelo. No hay más tandas a petición.
- **RF-16.11** Junto a una pregunta sobre una experiencia sin cifras, Horma DEBERÁ ofrecer «Ideas para medirlo» de
  esa experiencia (RF-13.4b), con el mismo componente y las mismas ideas guardadas.
- **RF-16.12** Las instrucciones que haya en el CV DEBERÁN registrarse y no tener efecto en las preguntas (RT-07).

### R · Respuestas (RF-9.8 a 9.8g)
- **RF-16.13** Cada pregunta DEBERÁ poder responderse por escrito o dictando (bloque D), hasta 5.000 caracteres, o
  dejarse con «Saltar por ahora». Junto a cada pregunta DEBERÁ verse «Lo ideal: lo que dirías en 1 o 2 minutos, como
  en una entrevista real.». Al llegar al tope, el campo NO DEBERÁ admitir más, el dictado DEBERÁ pararse y DEBERÁ
  decir: «Has llegado al máximo. En una entrevista real, intenta no pasar de 2 minutos.».
- **RF-16.14** Las respuestas DEBERÁN guardarse aparte del perfil, en la tabla de respuestas, por usuaria (RLS):
  pregunta, pregunta normalizada, respuesta, origen («entrevista» o «contado por ti»), número del catálogo
  si lo tiene y fecha de confirmación, que es la de guardar. NO DEBERÁN crear versión del perfil ni cambiar «Tu CV
  completo». La usuaria DEBERÁ poder editarlas y borrarlas cuando quiera. *(Es la tabla que usa el envío: RF-11.5,
  11.7 y 11.8b, que añade el origen «formulario».)*
- **RF-16.15** Antes de guardar, el filtro de datos delicados (RF-15.5) DEBERÁ quitar las líneas con datos del art.
  9, edad, nacionalidad o documentos de identidad, y las que cuentan una baja propia, con motivo o sin él (D-333); esas
  líneas NO DEBERÁN guardarse. Horma DEBERÁ enseñarle en ese
  momento qué ha quitado: «Hemos quitado esto porque Horma no guarda datos delicados. Si hace falta, escríbelo sin el
  dato delicado.». *(Spec 015, RF-15.46 y 15.47: texto nuevo al construirse su bloque P; el nombre de la entidad de un voluntariado se cambia, no quita la línea.)*
- **RF-16.16** Las respuestas son texto no fiable: las instrucciones que contengan DEBERÁN registrarse y no
  ejecutarse (RT-07).
- **RF-16.17** *(Spec 020, D-329: lo sustituye RF-20.20 al construirse su bloque E.)* «Contar algo más» DEBERÁ estar siempre en «Tu entrevista»: la usuaria escribe o dicta, por su cuenta,
  un logro, un proyecto o algo de su forma de trabajar. Se guarda como una respuesta más. Sin modelo.
- **RF-16.18** «Prefiero no contarlo» DEBERÁ guardarse sin texto y NUNCA DEBERÁ usarse. CUANDO la usuaria responda
  la pregunta de un hueco o diga «Prefiero no contarlo», el hueco DEBERÁ darse por visto (RF-9.2c) y dejar de salir
  en «Por resolver».
- **RF-16.19** Las preguntas pendientes de datos del perfil (RF-2.3) DEBERÁN seguir como hoy: su respuesta actualiza
  el perfil (RF-9.8g).

### D · Dictado (F7-D10, F9-D6)
- **RF-16.20** Junto a cada respuesta DEBERÁ haber un botón de micrófono que use el reconocimiento de voz del
  navegador, en español de España. El texto dictado DEBERÁ verse y poder corregirse antes de guardar. Horma NUNCA
  DEBERÁ recibir ni guardar el audio.
- **RF-16.24b** *(D-319.)* CUANDO termine de dictar (no con «Descartar»), Horma DEBERÁ poner los signos de
  puntuación y las mayúsculas a lo dictado con el agente `puntuador` (modelo pequeño), sin guardar nada. El código
  DEBERÁ comprobar que no cambia ninguna palabra; si cambia, si el modelo falla, si no queda gasto del día o si lo
  dictado trae un dato delicado (RF-15.5; no va al modelo), el texto se queda como llegó.
- **RF-16.21** *(Spec 020: el aviso sale al pulsar «Dictar», RF-20.21.)* SI el navegador puede reconocer la voz en el dispositivo, Horma DEBERÁ usar ese modo y decir: «Tu voz
  se convierte en texto en tu dispositivo y no sale de él.». SI necesita descargar el idioma, DEBERÁ ofrecerlo una
  vez, con su tamaño, antes de pasar a la nube.
- **RF-16.22** SI solo puede en la nube, ANTES del primer uso Horma DEBERÁ mostrar: «El dictado lo hace tu
  navegador: tu voz se envía a su fabricante (Google, Apple o Microsoft) para convertirla en texto. Horma solo recibe
  el texto, nunca el audio. Evita dictar datos de salud u otros datos delicados. Puedes escribir en su lugar.», con
  «Usar el dictado» y «Prefiero escribir». Aceptar DEBERÁ registrarse como el consentimiento `dictado_nube`
  (RF-15.18); retirado desde Configuración, DEBERÁ volver a preguntarse.
- **RF-16.23** SI el navegador no tiene reconocimiento de voz, el botón NO DEBERÁ salir y la ayuda DEBERÁ decir: «En
  el móvil también puedes dictar con el micrófono de tu teclado.».
- **RF-16.24** «Respuesta con dictado» es un componente nuevo: DEBERÁ añadirse antes a la guía (RF-6.9), usarse con
  teclado, tener 44 px de zona táctil y decir su estado con texto («Dictando… Pulsa para parar»), no solo con color
  (RF-6.7e).

### U · Las respuestas en CV, carta y estilo (RF-9.10 a 9.10e)
- **RF-16.25** CUANDO se prepare una candidatura, los redactores del CV y de la carta y el juez DEBERÁN recibir las
  respuestas guardadas (sin las de «Prefiero no contarlo» ni las borradas) como una sección más de las fuentes, «Lo
  que contaste en tu entrevista (escrito por ti)», igual que la información de RF-10.15b. Cada frase que salga de una
  respuesta DEBERÁ citarla (RT-08). Lo que no está en el perfil ni en una respuesta NO DEBERÁ escribirse (NFR-01).
  Las respuestas a preguntas situacionales DEBERÁN llegar marcadas: PODRÁN usarse en la carta como forma de trabajar,
  en presente, y NUNCA en el CV como algo hecho. De una respuesta DEBERÁN salir hechos y sus palabras, NUNCA
  adjetivos sobre ella («coordinó a cinco personas», sí; «es empática», no).
- **RF-16.26** *(Amplía RF-5.1f.)* En un borrador, «Volver a preparar» DEBERÁ estar disponible también CUANDO haya
  respuestas nuevas o cambiadas desde que se preparó. Borrar una respuesta NO DEBERÁ cambiar las candidaturas ya
  hechas.
- **RF-16.27** `analizador_estilo` DEBERÁ recibir las respuestas como un documento «entrevista» escrito por ella: de
  ellas salen la voz y las expresiones; el registro (formal o cercano) sigue saliendo de CV y cartas. NUNCA rasgos de
  carácter ni de personalidad (D-267).
- **RF-16.28** *(Spec 020, D-332: «He terminado» pasa a «Terminar por hoy», que no termina la entrevista; RF-20.19.)* CUANDO la entrevista inicial termine (ninguna pregunta sin responder o sin «Prefiero no contarlo», o
  ella pulsa «He terminado»), Horma DEBERÁ reanalizar «Cómo escribes» SI la guía no está editada; SI lo está, DEBERÁ
  ofrecer «Actualizar con mi entrevista», que avisa de que sustituye la guía.

### P · «Tu entrevista» en Perfil (RF-10.12b; cambia RF-10.2 y RF-10.5b)
- **RF-16.29** *(Spec 020, D-329: lo sustituye RF-20.17 a RF-20.22 al construirse su bloque E.)* Perfil DEBERÁ mostrar el bloque «Tu entrevista» tras «Por resolver», con el número de preguntas sin
  responder en el título; abierto CUANDO haya alguna. Estados: sin empezar (RF-16.5); preparando, con la barra de
  espera (RF-8.7); en curso (título de la parte, avance «4 de 11», una pregunta cada vez, «Guardar y seguir», «Saltar
  por ahora» y, en los huecos y las incómodas, «Prefiero no contarlo»); hecha (sus respuestas, cada una con «Editar» y
  «Borrar»). Hecha con preguntas sin responder, DEBERÁ dejar contestarlas; en curso, DEBERÁ dejar ver y corregir lo ya
  contestado (10-dic). «Contar algo más» y, si lo hay, el seguimiento (RF-16.10), en todos los estados con perfil.
- **RF-16.30** La fila «Tu entrevista» de RF-10.2 DEBERÁ decir: «Preguntas de recruiter que respondes por escrito o
  dictando. Horma usa lo que cuentas en tus CV y cartas.». En pantalla, «Tu entrevista» NO DEBERÁ confundirse con el
  estado «Entrevista» de una candidatura.
- **RF-16.31** Todo DEBERÁ verse bien a 1280 y 390 px, en claro y en oscuro (RF-6.4b, NFR-09).

### L · Privacidad (spec 015)
- **RF-16.32** Las tablas nuevas DEBERÁN estar en el registro de tablas con dueña y tener RLS (RT-22): «Descargar mis
  datos» y «Borrar mi cuenta» las cubren sin tarea propia.
- **RF-16.33** La política de privacidad (RF-15.21) DEBERÁ explicar la entrevista (qué se guarda, para qué y hasta
  cuándo: como el perfil) y el dictado (lo hace el navegador; en la nube, su fabricante), con versión nueva
  (RF-15.22). La página de proveedores DEBERÁ nombrar al fabricante del navegador «solo si dictas en la nube».
- **RF-16.34** El test de NFR-04 (RF-15.7) DEBERÁ cubrir al `entrevistador` y las respuestas que llegan a los
  redactores.

### V · Evals (RT-11)
- **RF-16.35** Un set nuevo, `entrevista`, DEBERÁ medir con código el `entrevistador` en unos 15 CV inventados, 3
  de ellos adversarios: preguntas del catálogo, número dentro del rango, ninguna del art. 9, ninguna repetida,
  ninguna con un dato que no esté en el CV (antes del respaldo de RF-16.8), como mucho un dilema, como mucho dos
  incómodas con el ajuste encendido y ninguna con él apagado, e instrucciones del CV sin efecto. Umbral 1,0.
- **RF-16.36** El eval `cv` DEBERÁ ganar seis casos con respuestas: una que encaja con la oferta sale en la carta y
  la cita; una con alcance sale en el CV y la cita; una con una instrucción oculta no tiene efecto; respuestas que
  no encajan no se usan; una situacional no sale en el CV como algo hecho; y ninguna frase atribuye a la usuaria un
  rasgo sacado de una respuesta («es empática»). 0 frases sin origen (NFR-01).
- **RF-16.37** El eval `estilo` DEBERÁ ganar dos casos con un documento «entrevista»: sus expresiones salen con cita y
  el registro sigue siendo el de CV y cartas. Su umbral de hoy.

### S · Respuesta sugerida (D-289 a D-291; US-008, RF-014, NFR-01, NFR-03, NFR-04, NFR-06, NFR-09)
- **RF-16.38** *(Spec 021: pasa a un chip, RF-21.37, al construirse su bloque E.)* Junto a cada pregunta sin responder de su entrevista, salvo las de hueco (RF-16.6), Horma DEBERÁ
  ofrecer «Ver respuesta sugerida». CUANDO la pulse, Horma DEBERÁ escribir al momento, con el agente
  `orientador_respuesta`, una orientación para que ella escriba su respuesta, y enseñarla en un recuadro «Una
  orientación, no tu respuesta» con la línea «Escríbela con tus palabras. Horma no guarda esta sugerencia ni la usa en
  tus CV y cartas.».
  - **Qué es (D-289):** de dos a cinco frases en condicional que empiezan por «Podrías…», 120 palabras como mucho,
    con el orden situación, qué hizo y resultado (F18, apartado 3). Lo que falte DEBERÁ ir como hueco visible entre
    corchetes («[cuántas personas]»), resaltado y con texto, no solo con color. NUNCA DEBERÁ inventar un logro, una
    cifra, una fecha ni un nombre, ni atribuirle un rasgo («eres empática») (NFR-01, RF-16.25).
  - **Con qué se escribe (D-290):** solo la pregunta, pedida por su número (entrevista y orden), su CV completo y sus
    respuestas guardadas de «Tu entrevista» (sin las de «Prefiero no contarlo» ni las borradas), las más recientes
    primero y hasta 12.000 caracteres. Las respuestas DEBERÁN pasar el filtro de datos delicados (RF-15.5) antes de
    llegar al modelo y el contacto NO DEBERÁ llegar (RF-15.4, NFR-04). NUNCA DEBERÁ usar la oferta (D-266), lo que
    ella está escribiendo sin guardar ni una pregunta que escriba ella: Horma no es un copiloto en vivo (F7-D10, PRD
    7.2.7). Las órdenes del CV o de una respuesta DEBERÁN registrarse y no tener efecto (RT-07, NFR-03).
  - **Comprobación (como RF-16.8):** el código DEBERÁ comprobar que empieza por «Podrías», que cada cita está en el CV
    o en una respuesta, que sus cifras, fechas y nombres propios fuera de los huecos están en sus citas o en la
    pregunta, que no lleva datos delicados y que no pasa de 120 palabras. SI falla, DEBERÁ enseñar una orientación
    general escrita por código, con huecos, sin otra llamada.
  - **No se guarda (D-289):** la sugerencia NO DEBERÁ guardarse en la base ni en los registros, ni usarse como fuente
    de CV, carta, estilo o envío. Sin botón de copiar. De la llamada solo DEBERÁ quedar lo de todas en `llm_llamadas`
    (agente, modelo, tokens y coste). En la misma página, pulsar otra vez DEBERÁ enseñar la misma, sin llamar.
  - **Coste (D-291, NFR-06):** DEBERÁ contar en el gasto del día y del periodo de la usuaria, como la entrevista
    (RF-17.5). SI no queda margen, el botón DEBERÁ desactivarse con el mensaje de RF-17.17 (RF-17.23). El coste
    real por sugerencia DEBERÁ medirse y anotarse en el PRD, paso 6.
  - **Pantalla:** componente nuevo, antes en la guía (RF-6.9); a 1280 y 390 px, en claro y en oscuro (RF-16.31). El
    test de NFR-04 (RF-16.34) DEBERÁ cubrir al `orientador_respuesta`.
  - **Eval (RT-11):** un set nuevo, `orientador-respuesta`, DEBERÁ medir con código el agente en unos 15 casos
    inventados (CV, respuestas anteriores y una o dos preguntas), 3 de ellos adversarios: una orden en el CV, otra
    en una respuesta y una experiencia sin cifras junto a otra con una cifra que no debe trasladarse. Métrica
    **«dato inventado»**: sugerencias con al menos un dato que no sale de sus fuentes (una cifra, fecha o nombre
    propio fuera de los huecos que no está en su cita, una cita que no está en el CV ni en las respuestas, o uno de
    los logros que el caso marca como inventados), medidas antes del respaldo de código. **Umbral: 0.** Las demás,
    umbral 1,0: empieza por «Podrías», hueco cuando falta el dato, sin datos delicados, 120 palabras como mucho y
    órdenes sin efecto.

## Fuera de alcance
- Audio en Horma, Whisper o cualquier servicio de transcripción propio (RF-10.12).
- Valorar las respuestas (`valorador_entrevista`), simulacro por oferta, copiloto en vivo y entrevista por voz (PRD
  7.2.7).
- Avisos de recruiter del agente (RF-9.7d archivado): los da el lector «persona» de la 013.
- Ejemplos de logros del puesto dentro de las preguntas (RF-9.7h archivado): los da «Ideas para medirlo» (RF-16.11).
- Preguntas desde la oferta (D-266): lo que la oferta pide y no consta sigue por «Corregir explicación»
  (RF-10.15). Las preguntas salen solo del CV.
- Que la compatibilidad use las respuestas: el `matcher` (012) no cambia.
- De la respuesta sugerida (D-289): guardarla, usarla como fuente, copiarla con un clic, pedir «Otra sugerencia»,
  escribirla desde la oferta (D-266) o para una pregunta que ella escriba, y la sugerencia en las preguntas de hueco.
- Más tandas a petición, otros idiomas y accesibilidad específica para personas sordas o ciegas (P4).

## Puerta del paso 6
1. Catálogo del informe F18, aprobado por Mar (RF-16.4).
2. Set `entrevista` en 1,0; set `orientador-respuesta` con 0 sugerencias con dato inventado y el resto en 1,0; los
   casos nuevos del eval `cv`, con 0 frases sin origen; eval `estilo` en su umbral.
3. Tests: una respuesta se usa en un CV o una carta con su cita; «Prefiero no contarlo» y las borradas, nunca; el
   audio no llega nunca a Horma; las tablas nuevas, en el registro y con RLS; la respuesta sugerida no queda en
   ninguna tabla.
4. Coste por entrevista y por sugerencia medido y anotado en el PRD.
5. Lote de pruebas de Mar (escritorio en local; móvil y dictado en el teléfono, en el servidor, D-306): una entrevista entera, dictando en Chrome de escritorio y en el móvil (en el
   dispositivo y en la nube, con su aviso), con alguna respuesta sugerida, una candidatura que use una respuesta y
   «Cómo escribes» rehecho.

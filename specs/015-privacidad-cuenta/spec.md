---
type: spec
title: privacidad y cuenta — Spec funcional
description: Requisitos en notación EARS de la spec 015 (paso 4 del PRD). Lo que llega al modelo (nombre, contacto y datos delicados fuera), borrar la cuenta con 30 días de gracia, descargar los datos, borrar un CV o una candidatura con todo lo derivado, Configuración con los consentimientos, textos legales y los arreglos de seguridad y plazos de F9. Cierra los nueve hallazgos de F9. Firmada el 7-dic. Bloque N (11-dic; paso 7, D-324): correo con tus ofertas nuevas, cada semana o cada día, con consentimiento y baja en un toque. Bloque O (11-dic, D-336): el archivo original del CV se borra al leerlo y solo se guarda, cifrado, si ella dice que sí cuando Horma se lo pregunta tras leerlo (D-353, 12-dic). Bloque P (20-dic; F27, D-366, D-367 y D-387): filtro de datos delicados ampliado y sin quitar lo del oficio, nombre de pila tapado en saludo y firma, voluntariados que se conservan sin el nombre de la entidad (sale en el CV solo con permiso expreso) y textos que no prometen el 100 %.
tags: [spec, rgpd, privacidad, cuenta, configuracion]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../013-calidad-cv-carta/spec.md]
generated: { at: 2026-12-07 }
verified: null
stale_after: null
---

# privacidad y cuenta — Especificación

**PRD:** paso 4 · US-003 · RF-012, RF-013 · NFR-04. Bloque N (paso 7; D-324): US-009 · RF-021 · NFR-06. Bloque O (D-336): US-003 · RF-012, RF-013 · NFR-04, NFR-09. Bloque P (D-366, D-367, D-387): US-003 · RF-012, RF-013 · NFR-04. Decisiones: F7-D7, F9-D1 a D8, D-039, D-262, D-264 y las tres de
Mar del 7-dic ([clarifications.md](./clarifications.md)).

## Contexto
Sin base legal no puede entrar ninguna usuaria que no sea Mar (R-04). El informe F9 encontró nueve fallos en el
código: el CV llega entero al modelo con el nombre y el contacto, no hay textos legales, no se puede borrar la cuenta
ni descargar los datos, y algunas tablas no tienen RLS. Esta spec los cierra y crea «Configuración» y los
consentimientos que reutilizan los pasos 6 y 7. Se prueba ya en el servidor (D-261, D-365). La evaluación de
impacto (DEP-03) y la asesoría legal (DEP-04) no bloquean construir: bloquean el paso 9.

## Requisitos (EARS)

### E · Entrada cerrada hasta el paso 9
- **RF-15.1** MIENTRAS `HORMA_ENTRADA` no valga `abierta`, solo DEBERÁN poder entrar las cuentas de `HORMA_ADMINS` y
  las de `HORMA_CUENTAS_PRUEBA`; cualquier otra cuenta de Google DEBERÁ ver «Horma aún no está abierta» y NO DEBERÁ
  crear una usuaria. MIENTRAS falten los datos de la responsable (RF-15.21), la entrada NO DEBERÁ abrirse aunque se
  pida.

### A · Lo que llega al modelo (NFR-04; hallazgo 4)
- **RF-15.2** *(Cambia RF-10.5f.)* Antes de subir su primer CV, «Sube tu CV» DEBERÁ pedir «Tu nombre completo (sale en tus CV y
  cartas; la IA no lo ve)» (D-367), prellenado con el nombre de su cuenta de Google. Sin nombre no se sube. El nombre DEBERÁ
  guardarse con el contacto (RF-13.24) y cambiarse desde Perfil, y NO DEBERÁ estar en el perfil que leen los agentes.
- **RF-15.3** El código DEBERÁ poner el nombre en «Tu CV completo», en la cabecera de los PDF y al pie de la carta
  (amplía RF-13.25).
- **RF-15.4** Antes de cada llamada al modelo, la puerta única (`horma.llm`) DEBERÁ sustituir por marcadores el nombre
  y los apellidos de la usuaria (en mayúsculas o minúsculas y con o sin tildes), su dirección postal y cualquier
  correo, teléfono o enlace, también de terceras personas. El nombre de pila a solas, según RF-15.43. Al volver la respuesta, DEBERÁ reponer los valores en la
  salida, de modo que las citas sigan casando con el CV (RT-08). *(RT-21 nuevo.)*
- **RF-15.5** Antes de llevar al modelo un CV, una carta o un texto que la usuaria escribe, el código DEBERÁ quitar las
  líneas en las que detecte datos suyos de salud o discapacidad, origen étnico, religión o creencias, opiniones, cargos o
  afiliación políticos o sindicales, vida u orientación sexual, datos genéticos o biométricos, estado civil, hijos, edad,
  fecha o lugar de nacimiento, nacionalidad, permiso de trabajo o de residencia, y DNI, NIE o pasaporte. Qué tiene que
  ver y qué no puede quitar, en RF-15.44 y RF-15.45; el nombre de la entidad de un voluntariado no quita la línea, se cambia
  (RF-15.47). El texto guardado del CV DEBERÁ ser ya el filtrado. El filtro de después
  (`quitar_sensibles`) DEBERÁ seguir como segunda barrera. En un CV, «baja por …» no quita la línea: antes del
  filtro, el código cambia la expresión por «Periodo cubierto» y apunta sus fechas como periodo cubierto (RF-9.1d,
  D-322); el motivo no se guarda. Lo mismo con «estar de baja» sin motivo, contado en primera persona (D-333). *(D-336)* El filtro actúa sobre el texto, no sobre el archivo, que puede llevar esos datos: por eso no se guarda sin consentimiento (RF-15.36).
- **RF-15.6** *(Cambiado por D-353; se construye en el bloque O.)* CUANDO el filtro quite líneas de un documento o cambie una baja por «Periodo cubierto» o el nombre de una entidad (RF-15.47), Horma
  DEBERÁ enseñar esas líneas, tal como estaban, en la pregunta de RF-15.37, nada más leerlo. NO DEBERÁ guardarlas en
  la base, en los registros ni en ningún otro sitio: al cerrar la pregunta, desaparecen (como en la entrevista, RF-16.15).
- **RF-15.7** Un test DEBERÁ recorrer todos los agentes con una usuaria de prueba con nombre, correo, teléfono,
  dirección y datos delicados de cada categoría de RF-15.5 sembrados en su CV, su contacto y sus textos, y DEBERÁ fallar
  si alguno aparece en lo que recibe el proveedor del modelo, también en el reintento y en la vía de lotes.

### B · Borrar y descargar (US-003; hallazgos 2 y 3)
- **RF-15.8** Configuración DEBERÁ tener «Descargar mis datos». CUANDO la usuaria lo pulse, DEBERÁ recibir al momento
  un ZIP con todo lo suyo: los datos de cada tabla con dueña (también notas, explicaciones e inferencias), los
  archivos originales que haya pedido guardar (RF-15.37), descifrados, su contacto y su identificador de Google en
  `cuenta.json` (son suyos y solo los descarga ella tras entrar; D-368, F27 H2), y un `LEEME.txt` que explica cada
  parte y dice que, de los demás, Horma solo tiene el texto leído. NUNCA DEBERÁ llevar datos de otras usuarias ni secretos.
  *(Los puntos de control, fuera: sustituido por RF-10.19. Los PDF que falten, RF-10.19e.)*
- **RF-15.9** Configuración DEBERÁ tener «Borrar mi cuenta». La confirmación DEBERÁ decir qué se borra y cuándo
  («Tu cuenta se cierra ahora y se borra del todo en 30 días. Si entras antes, puedes recuperarla. Después no se
  puede deshacer»), ofrecer «Descargar mis datos» antes y pedir que escriba «borrar».
- **RF-15.10** CUANDO la usuaria confirme, Horma DEBERÁ cerrar su sesión, cancelar sus tareas pendientes y dejar de
  tratar sus datos (ni tareas, ni notas de ofertas nuevas, ni alertas, ni envíos). SI entra en los 30 días siguientes,
  ENTONCES DEBERÁ ver «Tu cuenta se borrará el {fecha}» con «Recuperar mi cuenta» (todo vuelve como estaba) y «Seguir
  con el borrado».
- **RF-15.11** CUANDO pasen los 30 días, una tarea periódica DEBERÁ borrar todos sus datos: las filas de cada tabla con
  dueña, lo que cuelga de ellas (puntos de control de sus candidaturas), sus archivos en disco y su fila de
  `usuarias`. DEBERÁ quedar solo una línea sin datos personales («cuenta n.º X borrada el día Y»). Las copias de
  seguridad los pierden a los 14 días (D-264): del todo, a los 44 días.
- **RF-15.12** Borrar y descargar DEBERÁN recorrer por código el registro de tablas con dueña (RF-15.15); NO DEBERÁN
  depender de borrados en cascada ni de listas escritas a mano en cada sitio.
- **RF-15.13** *(Completa RF-10.14.)* CUANDO la usuaria elimine un CV, NO DEBERÁ quedar en ninguna tabla nada que
  salga solo de él: su texto, las citas que lo señalan y las versiones anteriores del perfil hechas con él. Las
  candidaturas ya hechas no se tocan (RF-10.14); se borran aparte (RF-15.14).
- **RF-15.14** Cada candidatura DEBERÁ poder borrarse desde ella misma («Borrar esta candidatura. No se puede
  deshacer»), con sus eventos, sus versiones del CV y sus puntos de control.
  *(Lo de los puntos de control, sustituido por RF-10.19; lo mismo en RF-15.11.)*
- **RF-15.15** Las tablas con datos de una usuaria DEBERÁN estar en un registro de tablas con dueña, con cómo se
  llega a ella (columna `usuaria_id` o la tabla de la que cuelgan). Un test DEBERÁ fallar SI una tabla de la base con
  `usuaria_id`, o con una clave hacia una tabla con dueña, no está en el registro o no tiene RLS. *(RT-22 nuevo.)*
- **RF-15.16** SI una cuenta lleva 12 meses sin entrar, ENTONCES Horma DEBERÁ avisarla al correo de su contacto y,
  SI no entra en el mes siguiente, borrarla como en RF-15.11. SI no tiene correo, ENTONCES se borra a los 13 meses.

### C · Configuración y consentimientos (RF-012)
- **RF-15.17** *(Spec 020, D-329: lo sustituye RF-20.24 y RF-20.25 (pestaña «Cuenta», que sustituye a Configuración; el nombre sale de la cabecera) al construirse su bloque C.)* Su nombre, en la cabecera de todas las pantallas («Tu cuenta» si aún no lo ha puesto), DEBERÁ abrir
  «Configuración», con tres apartados: «Tus consentimientos», «Tus datos» (descargar y borrar) y enlaces a la
  política de privacidad, a la lista de proveedores y al aviso legal. Configuración solo DEBERÁ tener preferencias de
  comodidad y consentimientos, NUNCA salvaguardas (los ajustes del envío llegan en el paso 7).
- **RF-15.18** Cada consentimiento DEBERÁ registrarse con su tipo, la versión del texto que vio, cuándo lo dio y cuándo
  lo retiró. «Tus consentimientos» DEBERÁ listar los vigentes, cada uno con «Retirar», de un clic (art. 7.3); al
  retirarlo, lo que se basaba en él DEBERÁ parar al momento. Sin ninguno: «Aún no has dado ningún consentimiento. Te
  lo pediremos antes de usar un dato que lo necesite».

### D · Textos legales (RF-013; hallazgo 1)
- **RF-15.19** *(Spec 019: lo cambia RF-19.23, que añade las condiciones de uso.)* Bajo «Entrar con Google» DEBERÁ decir: «Al entrar aceptas la política de privacidad y confirmas que
  tienes 16 años o más. De Google solo tomamos un identificador, y tu nombre y tu correo para rellenar tu contacto:
  puedes cambiarlos.»
- **RF-15.20** *(Spec 021: mismo texto, plegado encima del botón, RF-21.20, al construirse su bloque P.)* «Sube tu CV» DEBERÁ decir, antes de subir: «Horma lee tu CV con un modelo de IA (Claude, de
  Anthropic, en EE. UU.) para crear tu perfil. Antes de enviarlo quitamos tu nombre completo, tu contacto y tu
  dirección, y las líneas con datos delicados que detectamos (salud, creencias, estado civil, edad, nacionalidad…): te
  enseñamos cuáles. Puede escaparse alguna: mejor no los incluyas. Después de leerlo, borramos el archivo, salvo que nos pidas guardarlo.
  Puedes borrar tu CV cuando quieras.»
- **RF-15.21** *(Spec 019: RF-19.20 y RF-19.24 añaden las condiciones de uso, el punto de contacto y Stripe.)* Horma DEBERÁ publicar, sin sesión y enlazadas desde la portada y Configuración: la política de
  privacidad (primera capa de F9, apartado 11, y segunda capa completa: responsable, finalidades, bases, plazos
  —también los 30 días de gracia y los 14 de las copias—, derechos, reclamación ante la AEPD, uso de IA y edad
  mínima), la lista de proveedores que tratan datos (quién, para qué y en qué país) y el aviso legal (LSSI, art. 10).
  Los datos de la responsable DEBERÁN salir de los ajustes del servidor, no del código.
- **RF-15.22** La política DEBERÁ llevar versión y fecha. Horma DEBERÁ registrar qué versión vio cada usuaria y cuándo.
  CUANDO cambie la versión, la usuaria DEBERÁ verla al entrar, con lo que cambia, antes de seguir.

### S · Seguridad, plazos y registros (hallazgos 5 a 9)
- **RF-15.23** Los puntos de control de LangGraph DEBERÁN tener RLS: cada conexión solo DEBERÁ leer y escribir los
  hilos de las candidaturas de su usuaria.
  *(Sustituido por RF-10.19: no hay puntos de control.)*
- **RF-15.24** La conexión de la app solo DEBERÁ poder añadir filas a `llm_llamadas`. `/costes` y las alertas DEBERÁN
  leer solo agregados sin identificadores de tareas ni de usuarias.
  *(Spec 017, RF-17.57, D-428: excepción construida en su bloque Y (T29 y T30): un administrador lee, una a una, las llamadas de sus propias candidaturas, por `traza_de_candidatura`; la conexión de la app sigue sin leer `llm_llamadas`.)*
- **RF-15.25** La cookie de sesión NO DEBERÁ llevar el identificador de Google; ser administradora se comprueba en la
  base en cada petición de administración.
- **RF-15.26** Una tarea periódica DEBERÁ borrar: `llm_llamadas` de más de 12 meses; tareas e importaciones terminadas
  de más de 90 días. El registro de accesos (IP y ruta) DEBERÁ durar 30 días como máximo; la API no DEBERÁ llevar otro
  en producción.
- **RF-15.27** «Exportar» un caso de nota y `--traza` DEBERÁN estar solo para administradoras y solo con sus propios
  datos, y DEBERÁN escribir en una carpeta que git ignora, con la marca «datos reales». La CI DEBERÁ fallar SI un
  archivo con esa marca entra en el repo.
- **RF-15.28** `docs/revision-lineas-rojas.md` DEBERÁ listar a cada proveedor que recibe datos de usuarias, con qué
  recibe y dónde: Anthropic, Google, Apify, Netcup, OVH, Sentry y el servicio de aviso (y SES al llegar el paso 7).

### N · Correo con tus ofertas nuevas (D-324, (2); paso 7; PRD RF-021, US-009)
Se construye tras el resto del paso 7, que trae el correo saliente (SES) y las tareas periódicas que no se repiten.
- **RF-15.29** «Cuenta» (RF-20.24) DEBERÁ tener el apartado «Correo con tus ofertas nuevas», apagado de fábrica, con
  «Cada semana» (marcada al encenderlo) o «Cada día». Encenderlo DEBERÁ pedir el consentimiento `correo_ofertas`
  (RF-15.18) con este texto: «Te enviamos por correo tus ofertas nuevas que cumplen "Qué buscas", [cada semana / cada
  día], a tu correo de contacto. Puedes darte de baja en un toque desde cada correo o aquí.». Sin correo de contacto
  (RF-13.24), el apartado DEBERÁ decirlo y llevar a «Tu perfil» para añadirlo.
- **RF-15.30** CUANDO toque (cada semana, los lunes a las 8:00 de Madrid; cada día, a las 8:00), Horma DEBERÁ preparar
  el correo con las ofertas que han llegado desde el anterior, siguen vigentes (RF-14.20), cumplen «Qué buscas» y no
  ha descartado. Una oferta NUNCA DEBERÁ salir en dos correos. SI no hay ninguna, NO DEBERÁ enviarse nada.
- **RF-15.31** Con pase, el correo DEBERÁ llevar hasta 10 ofertas, de nota 50 o más, de más a menos compatible; lo
  que falte por puntuar se puntúa antes, con el tope de lo que Horma hace sola (RF-17.12, D-274) y, si se acaba, esas
  van detrás, sin nota y por parecido (RF-8.4d). En el gratuito, las 10 más parecidas, sin nota (no puntúa sola,
  RF-17.11b).
- **RF-15.32** Cada oferta DEBERÁ llevar su título, la empresa, el lugar y, si la tiene, la nota con su veredicto
  (RF-12.25), con un enlace a esa oferta en Horma. Al final, «Ver todas en Horma» y, si hay más, «Y N más en Horma».
  Los textos de la oferta DEBERÁN ir escapados: ninguna instrucción de una oferta tiene efecto (RT-07). Sin modelo al
  escribirlo. Ni el CV ni el perfil DEBERÁN ir en el correo.
- **RF-15.33** Cada correo DEBERÁ tener «Darme de baja», que funciona en un toque y sin entrar en Horma (enlace firmado
  y la cabecera de baja en un clic de los buzones). Darse de baja DEBERÁ retirar el consentimiento al momento (RF-15.18)
  y enseñar: «Ya no te enviamos ofertas por correo. Puedes volver a activarlo en Cuenta.».
- **RF-15.34** El envío DEBERÁ poder lanzarse dos veces sin mandar dos correos (una vez por usuaria y periodo) y
  quedar registrado sin el contenido: usuaria, fecha, número de ofertas y resultado. Un rebote o una queja del buzón
  DEBERÁN apagar el correo de esa usuaria y avisarla en «Cuenta». *(Matiza RT-20, como RF-19.13.)* El correo va a la
  propia usuaria, no a una empresa: DEBERÁ salir aunque `HORMA_ENVIO_MODO` siga en `prueba`, solo a su correo de
  contacto y solo con `correo_ofertas` vigente. Ninguna otra dirección se salta el guardia.
- **RF-15.35** La política de privacidad DEBERÁ explicar este correo (qué se envía, a qué dirección, con qué
  proveedor y cómo darse de baja), con versión nueva (RF-15.22). Lo nuevo que se guarde DEBERÁ estar en el registro de
  tablas con dueña (RF-15.15).

### O · El archivo original del CV (D-336, D-343, D-353; PRD US-003 · RF-012, RF-013 · NFR-04, NFR-09)
Vale para todo documento subido (CV y cartas).

- **RF-15.36** CUANDO Horma haya leído un documento, NO DEBERÁ conservar el archivo, salvo lo dicho en RF-15.37. Se
  quedan el texto filtrado (RF-15.5) y una huella del archivo (SHA-256); las líneas quitadas, no (RF-15.6). Un documento es
  repetido (RF-10.18d) SI su huella coincide con la de otro suyo.
- **RF-15.37** *(D-353: sustituye a la casilla de D-336.)* CUANDO Horma haya leído lo subido en «Sube tu CV» o «Subir
  archivos», DEBERÁ preguntar, una vez por subida y siempre, haya detectado algo o no:
  - **Alerta, solo si el filtro quitó o cambió algo (RF-15.6):** «Hemos visto datos delicados en «nombre.pdf»», con sus
    líneas, y *(texto nuevo en el bloque P, RF-15.46)* «Los hemos quitado del texto: no llegan a la IA ni los guardamos. Si alguna línea hace falta (p. ej., un
    voluntariado), escríbela en tu perfil sin el dato delicado.»
  - **Pregunta:** «¿Guardamos tu archivo original? Irá cifrado, para que puedas verlo y descargarlo aquí. Puede llevar
    datos delicados (salud, discapacidad, creencias, una foto…): si pulsas «Guardar el original», consientes que los
    guardemos con él. Puedes borrarlo cuando quieras.»
  - **Botones:** «Guardar el original» y «No guardarlo», con el mismo peso y sin ninguno elegido de antemano. Con
    varios archivos, una sola pregunta para todos («Guardar los originales» y «No guardarlos»).

  Solo con «Guardar el original» se guardan los archivos de esa subida y se registra el consentimiento `cv_original` con
  la versión y el texto (RF-15.18; art. 9.2 a). SI ella cierra la pregunta, recarga o sale sin contestar, ENTONCES no se
  guarda; el documento ya está leído. Mientras contesta, el archivo NO DEBERÁ quedar en el servidor: lo vuelve a mandar
  su navegador. SI el archivo es repetido de un documento sin original, ENTONCES se hace la misma pregunta y, si dice
  que sí, se le añade, sin crear otro. La pregunta NUNCA DEBERÁ decir que un documento no lleva datos delicados: el
  filtro puede no verlos. ⚖️ El texto de la pregunta, con el dosier de la consulta (D-334).
- **RF-15.38** El archivo guardado DEBERÁ ir cifrado con una clave propia, envuelta con la clave maestra
  (`HORMA_CLAVE_DATOS`), que NUNCA DEBERÁ estar en la base ni en las copias de la base y de los documentos
  (RF-18.14). Solo se descifra en memoria, para su dueña. SI falta la clave maestra o no abre el archivo, ENTONCES
  NO se guarda nada en claro y Horma avisa «No hemos podido guardar el archivo original; tu
  documento se ha leído bien.», y «Ver» enseña el texto leído.
- **RF-15.39** Con original, «Ver» y «Descargar» DEBERÁN funcionar como hoy (RF-2.1c, RF-10.14c). Sin él, «Ver»
  DEBERÁ enseñar el texto leído, con «Esto es el texto que Horma ha leído; no guardamos tu archivo.», y NO DEBERÁ
  haber «Descargar».
- **RF-15.40** Cada documento con original DEBERÁ tener «Borrar el original», con confirmación («Borramos el archivo.
  El texto que Horma ha leído se queda»). El archivo y su clave se borran también al borrar el documento
  (RF-15.13), al borrar la cuenta (RF-15.11, a los 30 días) y por inactividad (RF-15.16).
- **RF-15.41** CUANDO la usuaria retire `cv_original` en «Tus consentimientos», Horma DEBERÁ borrar al momento todos
  sus originales. «Borrar el original» del último que quede NO retira el consentimiento. Con él o sin él, Horma
  vuelve a preguntar en cada subida (RF-15.37).
- **RF-15.42** Al desplegar, con el OK de Mar (D-340, T36), los originales guardados antes de este bloque DEBERÁN
  borrarse donde estén (su Horma local o, tras la mudanza, producción), guardando antes su huella: no tienen
  consentimiento. Con el mismo OK se vacían las líneas quitadas ya guardadas (RF-15.6; D-353). Hasta entonces los
  originales DEBERÁN contar como «sin original» (RF-15.39). La política de privacidad DEBERÁ decir
  qué se guarda, cómo y cuánto: en la versión única del paso 7 si aún no ha salido (D-311, como D-321); si no, con
  versión nueva (RF-15.22).

### P · Filtro ampliado, nombre de pila y voluntariados (F27, H1, H8 y H10; D-366, D-367, D-387; PRD US-003 · RF-012, RF-013 · NFR-04)
- **RF-15.43** *(D-367; amplía RF-15.4.)* La puerta única DEBERÁ tapar también el nombre de pila a solas donde es seguro
  que es el suyo: al firmar («Un saludo, Lucía», «Atentamente,» y «Lucía» en la línea siguiente, «Fdo.: Lucía»), al presentarse («Soy
  Lucía», «Me llamo Lucía») y con la inicial de un apellido («Lucía F.»). En cualquier otro sitio NO DEBERÁ taparlo: «Mar», «Rosa» o «Pilar»
  también son palabras («Hotel Mar», «soy clara y directa»).
- **RF-15.44** *(D-366; precisa RF-15.5.)* El filtro DEBERÁ ver un dato suyo también sin etiqueta ni palabra clave:
  - **En cualquier línea:** lo que dice de sí misma («Tengo TDAH», «Soy ecuatoriana», «Tengo 42 años»), lo que va solo entre
    separadores («Celiaca», «Testigo de Jehová», «Natural de Quito»), un cargo sindical o de representación («Delegada
    sindical de CCOO», «Miembro del comité de empresa»), un cargo político con el partido («Concejala de Podemos») y las
    etiquetas en español, inglés, catalán, gallego y euskera («Nationality: Spanish»).
  - **Solo en la cabecera de un documento** (hasta el primer apartado, y bajo «Datos personales»): un gentilicio, una edad
    o una fecha sueltos («Española», «42 años», «12/03/1985»). La fecha, solo si por el año puede ser la de nacimiento.
- **RF-15.45** El filtro y su segunda barrera NO DEBERÁN quitar lo que habla del oficio, de los estudios o de otras
  personas: «Técnico Superior en Imagen para el Diagnóstico», «Profesora de Religión», «Enfermera en la Unidad de Salud
  Mental», «Integradora social con población gitana», «Practicante de Contabilidad», «Universidad Católica». Las dos
  barreras DEBERÁN usar el mismo criterio para lo que viene de ella. Ante la duda entre un dato suyo y una línea útil,
  el filtro quita: ella ve la línea y puede escribirla sin el dato. Para un voluntariado manda RF-15.47.
- **RF-15.46** *(D-366.)* Ningún texto de Horma DEBERÁ prometer que quita, no guarda o no envía todos los datos delicados:
  dice «los que detectamos». Textos ⚖️ (los de la política y el de la entrevista, con el dosier de la consulta, D-334):

  | Dónde | Texto |
  |---|---|
  | Política, «Quién más los ve» | «Antes de enviar tu CV al modelo, quitamos tu nombre completo, tu contacto y tu dirección, y las líneas con datos delicados que detectamos (salud, creencias, estado civil, edad, nacionalidad…). Te enseñamos cuáles y no las guardamos. Las detecta un programa y puede escaparse alguna: mejor no las incluyas.» |
  | Política, «Tu entrevista y el dictado» | «Antes de guardarlas quitamos las líneas con datos delicados que detectamos y te enseñamos cuáles.» · «sin tu nombre completo ni tu contacto» (respuesta sugerida y signos) · «Si detectamos un dato delicado, no se le envía.» |
  | Proveedores, Anthropic | «El texto de tu CV, tu perfil y la oferta que necesita cada paso, sin tu nombre completo ni tu contacto y sin los datos delicados que detectamos. Es el modelo de IA que prepara tu perfil, tus notas y tus documentos.» |
  | «Sube tu CV» | RF-15.2 y RF-15.20 |
  | Aviso de la entrevista (cambia D-276) | «Cuenta solo lo profesional. No hace falta que hables de salud, familia, creencias ni de nada personal: Horma quita los datos delicados que detecta, pero puede escaparse alguno.» |
  | Al quitar algo de una respuesta | «Hemos quitado esto porque parece un dato delicado. Si hace falta, escríbelo sin él.» |
  | Al subir, líneas quitadas (cambia RF-15.37) | «Los hemos quitado del texto: no llegan a la IA ni los guardamos. Si alguna línea hace falta, escríbela en tu perfil sin el dato delicado.» |
  | Al subir, nombre cambiado, con sus líneas | «Hemos cambiado el nombre de esta entidad por «una entidad social», porque puede revelar un dato delicado. Así lo lee la IA y así sale en tu CV. Si quieres que salga el nombre, ponlo en tu perfil, en ese voluntariado.» (en un empleo, «en ese empleo»; con varias, en plural) |
  | Al escribirlo a mano (perfil, entrevista o CV y carta de una candidatura) | «Hemos cambiado el nombre de la entidad por «una entidad social», porque puede revelar un dato delicado.» |
  | Perfil, en ese dato | Sin nombre: «En tu CV sale «una entidad social» y la IA no ve el nombre.» y «Poner el nombre». Con él: «En tu CV y tu carta sale «Parroquia San Juan». La IA no lo ve.», «Cambiar» y «Quitar el nombre» |
  | Ventana «El nombre de la entidad» ⚖️ | «Este nombre puede revelar un dato delicado (creencias, salud, orientación sexual, ideas políticas, sindicato u origen). Si pulsas «Que salga el nombre», consientes que Horma lo guarde, cifrado, y lo ponga en los CV y cartas que descargues o envíes. La IA no lo ve. Puedes quitarlo cuando quieras; lo que ya hayas descargado o enviado no cambia.» Botones, con el mismo peso: «Que salga el nombre» y «Dejar «una entidad social»» |
  | Política, apartado nuevo «Tus voluntariados» | «Si has hecho voluntariado en una entidad que puede revelar un dato delicado (una parroquia, una asociación LGTBI, un sindicato…) y la detectamos, cambiamos su nombre por «una entidad social» antes de guardarlo y de enviarlo al modelo. Si quieres que salga en tu CV y tu carta, pon el nombre en tu perfil: lo guardamos cifrado, con tu consentimiento, y no se envía al modelo. Puedes quitarlo cuando quieras; en las copias de seguridad sigue, cifrado, como mucho 14 días. El nombre de las empresas en las que has trabajado sí lo lee el modelo, salvo el de una entidad LGTBI que detectemos.» |
  | Portada, «Tu entrevista» | «Responde por escrito o dictando preguntas de recruiter. Horma usa lo que cuentas en tus CV y cartas, y quita los datos delicados que detecta.» |

  Los de la política van en la versión única del paso 7 si aún no ha salido (D-311); si no, con versión nueva (RF-15.22).

**Voluntariados (D-387 y D-388)**
- **RF-15.47** *(Precisa RF-15.5.)* CUANDO un voluntariado lleve el nombre de una entidad que puede revelar religión o creencias,
  orientación o identidad sexual, salud o discapacidad, ideas políticas, sindicato u origen étnico, el código DEBERÁ cambiar ese
  nombre por «una entidad social» y conservar el resto: «Voluntaria en la Parroquia San Juan, 2019-2021, reparto de alimentos»
  pasa a «Voluntaria en una entidad social, 2019-2021, reparto de alimentos».
  - **Dónde:** antes de guardar y antes de lo demás del filtro, en todo lo de RF-15.5: CV y cartas que sube, perfil, entrevista,
    correcciones de una oferta y el CV y la carta que edita en una candidatura. El nombre NO DEBERÁ llegar al modelo ni
    guardarse en la base ni en los registros, salvo con RF-15.48.
  - **Qué es un voluntariado:** la línea lo dice («voluntaria», «voluntariado», «colaboré con», «catequista»), va bajo un apartado
    de voluntariado u otras actividades o es una actividad del perfil. El nombre puede ir en la línea de al lado.
  - **Lo que lo siga revelando en esa línea** (siglas entre paréntesis, «catequesis para niños», «apoyo a personas LGTBI») se
    quita por tramos entre separadores; si no se puede separar, se quita la línea, como en RF-15.5.
  - **«Catequista»** ya lo revela: pasa a «Voluntariado» y, si la línea no nombraba una entidad, a «Voluntariado en una
    entidad social»; se conservan las fechas y el resto. «Catequista, 2019-2021» pasa a «Voluntariado en una entidad
    social, 2019-2021». En esa línea se quita también lo que quede de comunión, poscomunión, confirmación,
    bautismo o sacramentos; en un empleo que no dice «catequista», «confirmación de pedidos» no se toca. Si no se puede
    separar sin dejar un resto suelto, se quita la línea.
  - **Se queda igual** lo que no revela nada («Cruz Roja», «banco de alimentos», «un hospital») y a quién ayudaba («personas
    mayores», «pacientes»). El texto neutro es el mismo en todos los casos: uno por categoría la delataría.
  - **Un empleo** conserva el nombre («Administrativa en la Parroquia San Juan», «Administrativa en CCOO»), salvo en una entidad
    LGTBI: ahí se cambia como en un voluntariado, en vez de quitar la línea, y ella decide si el nombre sale (RF-15.48; D-388).
- **RF-15.48** *(Art. 9.2 a; cambia RT-09 y la línea roja del art. 9.)* Ella DEBERÁ poder poner el nombre real en ese dato de su
  perfil, en la ventana de RF-15.46. Solo con «Que salga el nombre» se guarda, cifrado con la clave maestra, junto a su contacto y
  fuera del perfil, y se registra el consentimiento `nombre_entidad` con su versión y su texto (RF-15.18). SI no elige, cierra la
  ventana o falta la clave maestra, ENTONCES no se guarda y sale el texto neutro.
- **RF-15.49** Con permiso, el código DEBERÁ poner el nombre solo al componer un PDF: el de «Tu CV completo», el del CV y el de la
  carta. En las respuestas de un formulario y en todo lo que lee o escribe la IA, el texto neutro. Un nombre NUNCA DEBERÁ salir en
  otro voluntariado: ante la duda, el texto neutro. La puerta única DEBERÁ tapar también los nombres guardados (RF-15.4). Un PDF con uno de
  esos nombres NO DEBERÁ guardarse en claro: el de una candidatura se compone al abrirlo, y la copia de lo enviado (RF-11.13) va cifrada.
- **RF-15.50** «Quitar el nombre» (ese) o retirar `nombre_entidad` en «Tus consentimientos» (todos) DEBERÁ borrarlo al momento, con
  las copias de PDF cifradas que lo lleven; desde entonces sale el texto neutro, también en los PDF ya aprobados. Se borra también
  al borrar ese dato del perfil y con la cuenta (RF-15.11). «Descargar mis datos» DEBERÁ llevar los nombres, legibles, en
  `cuenta.json` (RF-15.8).

  | Dónde | Si no elige | Si pone el nombre |
  |---|---|---|
  | Al subir el CV | La línea, tal como estaba, y el aviso; al cerrar, la línea desaparece (RF-15.6) | Igual: el nombre se pone después, en el perfil |
  | Su perfil | «una entidad social» y «Poner el nombre» | «una entidad social (1)» y, debajo, el nombre, con «Cambiar» y «Quitar el nombre» |
  | CV y carta en pantalla | «una entidad social» | «una entidad social (1)» y «En el PDF sale el nombre que pusiste.» |
  | PDF del CV y de la carta | «una entidad social» | «Parroquia San Juan» |
  | «Descargar mis datos» | El texto neutro | El texto neutro en los datos; el nombre, en `cuenta.json` y en los PDF |

Límites escritos (D-366): un filtro de patrones no lo ve todo: una enfermedad poco común, un dato contado con rodeos o un nombre
de pila en mitad de una frase pueden pasar. Lo ya guardado no se vuelve a filtrar solo (T47).

Límites escritos (D-387): una entidad que no está en las listas («Arcópoli») pasa; si la línea no deja claro que era un voluntariado,
cuenta como empleo; «una entidad social» le cuadra menos a un partido o a un sindicato, y el resto de la línea puede dar pistas.

Límites escritos (D-336): el cifrado no protege si alguien toma el control del servidor en marcha; si se pierde la
clave maestra, se pierden los originales, no el texto; quien entre en la cuenta del proveedor del servidor puede llegar a ellos (D-365); las copias anteriores a un borrado lo conservan, cifrado,
hasta 14 días.

## Fuera de alcance
- Ajustes de comodidad en Configuración (tú o usted, nombre en las cartas, género de los puestos, avisos, consumo):
  siguen en `mejoras-futuras.md`. El de la entrevista, «Incluir preguntas difíciles», llega en el paso 6 (spec 016,
  RF-16.7b; D-270).
- «Guardar para reutilizar» la fecha de nacimiento, la nacionalidad y el permiso (F9-D3) y los consentimientos del
  envío: paso 7 (spec 011, parte 2). El dictado en la nube: paso 6 (spec 016).
- La evaluación de impacto en Gestiona RGPD (DEP-03), el registro de actividades y la asesoría legal (DEP-04): fuera
  del código, antes del paso 9.
- La marca de «generado con IA» (F9-D7): espera a la asesoría.

## Puerta del paso 4
1. Los nueve hallazgos de F9 cerrados (tabla en [clarifications.md](./clarifications.md)), cada uno con su test.
2. El test de RF-15.7 (ningún prompt lleva contacto ni datos delicados) y el de RF-15.15 (registro y RLS), en la CI.
3. El eval `perfil` con los marcadores, sin bajar de su umbral.
4. Mar prueba en el servidor, con una cuenta de prueba: subir un CV con datos delicados y verlos quitados, descargar
   sus datos, borrar un CV, borrar una candidatura, borrar la cuenta, recuperarla y borrarla del todo (la tarea de RF-15.11 se lanza a
   mano con la fecha adelantada, solo sobre la cuenta de prueba).

**Bloque O:** tests de RF-15.36 a RF-15.42; capturas a 1280 y 390 px, en claro y en oscuro; y Mar, en local, sube un
CV con un dato delicado y otro sin él, contesta «No guardarlo» y «Guardar el original», los ve, borra un original y
retira el consentimiento.

**Bloque P:** tests de RF-15.7 y RF-15.43 a RF-15.50; el eval `perfil`, pasando por el filtro como en producción y con un caso más (un
voluntariado en una parroquia), sin bajar de su umbral (≤ 0,6 USD); capturas a 1280 y 390 px, en claro y en oscuro, de las pantallas cuyo texto cambia.

**Bloque N (en la puerta del paso 7):** tests de RF-15.30 a RF-15.34 con el reloj falso y el correo simulado (sin
repetir ofertas, sin correo vacío, baja en un toque y dos lanzamientos con un solo correo); y Mar recibe uno real en su
buzón, lo lee en el móvil y se da de baja desde él.

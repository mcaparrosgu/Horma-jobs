---
type: clarifications
title: Rediseño «Calma» y «Avísame» — Aclaraciones
description: Decisiones ya tomadas, lo que Mar tiene que mirar y supuestos técnicos de la spec 021 (paso 13 del PRD), a partir de la auditoría F31 y de D-392 a D-399.
tags: [aclaraciones, frontend, rediseno, correo, privacidad]
status: active
sources: [../prd.md, ../006-rediseno-2c/spec.md, ../020-perfil-cuenta/spec.md]
generated: { at: 2026-12-23 }
verified: { by: human, at: 2026-12-23 }
stale_after: null
---

# Rediseño «Calma» y «Avísame» — Aclaraciones

El estado está en [specs/index.md](../index.md). Los R-n son los problemas de la auditoría F31; las D-n, decisiones de
Mar (documentos de trabajo, fuera del repositorio).

## Decisiones ya tomadas (no se repreguntan)

| Tema | Decisión | De dónde |
|---|---|---|
| Cuándo | Antes de las cinco personas, del 24-dic al 3-ene, en el carril A. El cobro (019), del 4 al 6-ene; si algo se retrasa, cede el cobro | D-392, D-398 |
| Aspecto | Dirección A «Calma» (esquinas redondeadas, aire, un solo botón de color por vista) con la tarjeta de oferta de la dirección B. Misma tipografía | D-397 |
| Acento | #C2F8CB (recomendado) o #B2FFFF. Mar lo cierra con la muestra; si no contesta, #C2F8CB | D-395, D-397 |
| Navegación | Cinco destinos: Ofertas, Candidaturas, Entrevista, Perfil y Cuenta. Menú lateral flotante en el ordenador; barra flotante abajo en el móvil; siempre presente | D-395, D-397 |
| Perfil | Las vistas, en pestañas | D-397 |
| Entrevista | Pestaña propia y formato de conversación | D-395 |
| Tema | Sol y luna, en el menú | D-395 |
| Textos | Menos texto. Masculino genérico | D-395, D-396 |
| Datos de Mar | Su nombre, NIF, domicilio y correo como responsable, nunca en la demo, las capturas, el vídeo ni los ejemplos: «mis datos no se suben» | Mar, 23-dic |
| Plazo de «Avísame» | Un correo confirmado se guarda 6 meses como máximo si la venta no abre | D-401 |
| Fuera | La línea «Hoy» y la Candidatura reordenada: mejora posterior | F31, apartado 7 |
| «Avísame» | Campo de correo en la portada, con consentimiento, confirmación por correo, baja fácil, borrado y línea en la política. Los clics se cuentan por plan, sin guardar quién pulsa | D-394, D-399 |
| Demo pública y vídeo | Pantallas reales con respuestas grabadas, sin IA ni servidor; persona y ofertas inventadas; se puede pulsar, no subir ni escribir; aviso «Demo con datos inventados»; en el portfolio de Mar, sin enlazar hormajobs.com. Sale el 4-ene. El correo de ofertas nuevas (015, bloque N) pasa al 7 y 8-ene | D-400 |
| Precios que se enseñan | Pase de 30 días, 9,99 €, 20 candidaturas. Paquete de 5 candidaturas, 3,99 €, no caduca. Con IVA | D-286, D-288 → D-406 (pase, 12,99 €) |

## Lo que tiene que mirar Mar (toca datos personales o lo que se ve)

| N.º | Qué | Recomendación |
|---|---|---|
| M1 | El acento, con la muestra de T01 | #C2F8CB: su tono fuerte (#1F7A3A) se lee como «bien» y se separa mejor del azul de los enlaces del navegador |
| M2 | El consentimiento, los dos correos y la línea de la política de «Avísame» (spec, bloque A) | Los textos propuestos, antes de encender |
| M3 | Cuánto se guarda un correo confirmado si la venta no abre | Decidido: 6 meses como máximo; después se borra sin avisar (D-401) |
| M4 | Los textos legales que cambian de sitio (spec, bloque L) | Decidido: firmados con la spec (D-401). Ninguno cambia de contenido; todos quedan antes de la acción que cubren |

## Supuestos (D-262: lo técnico con una sola salida razonable)

| N.º | Supuesto | Por qué |
|---|---|---|
| S1 | El acento es una sola variable (`--accent`) y su tono fuerte, otra (`--accent-strong`). El resto de tokens derivan de ellas | Cambiar de acento es tocar dos líneas en `tokens.css`, no buscar por el código |
| S2 | La muestra son capturas de Ofertas con cada acento, sacadas con `tests/capturas.js`. No hay selector de acento en la web | Un selector para una decisión de un día sería código que luego se borra |
| S3 | Con el verde pastel, en claro cada relleno lleva borde fino del tono fuerte; foco y líneas de selección, en el tono fuerte; enlaces y textos, en el color del texto. En oscuro, solo el pastel. La etiqueta de puesto, casi gris, no cambia (D-404) | El pastel sobre el fondo claro no se ve solo; el tono fuerte da más de 3:1 |
| S4 | Los bordes de los campos siguen con 3:1; el gris claro queda para paneles y separadores | RF-6.7 y WCAG 1.4.11: un campo tiene que distinguirse; un panel, no |
| S5 | Los motivos de la compatibilidad siguen bajo «Por qué te la recomendamos» o «Por qué no» (RF-12.41), y se añade la lista «Te falta o no consta». No se rotulan «Encaja» | F31 proponía dos listas, «Encaja» y «Te falta». El motivo que escribe el `matcher` no dice si es a favor o en contra: bajo «Encaja» podría salir algo falso. Separarlos pediría cambiar el prompt y medirlo (gasto) |
| S6 | «Guardadas» filtra las ofertas guardadas que ya existen (RF-17.21). No hay un marcador nuevo para cualquier oferta | Un marcador general pide tabla y reglas nuevas; se puede añadir si alguien lo echa en falta |
| S7 | «Añadidas por mí» y «Empleo público» salen de «Mostrar» y pasan a «Filtros» | «Mostrar» queda en cuatro estados; ninguna función se pierde |
| S8 | La pregunta «Has cambiado lo que buscas. ¿Lo aplico también a lo que envío por ti?» se queda en Ofertas, encima de la lista y solo si el envío está activo | Es la consecuencia de guardar «Qué buscas»: en otra página no se vería |
| S9 | «Parar todo» sigue a la vista en Candidaturas mientras el envío está activo | RF-11.22b: es una salvaguarda y no se pliega |
| S10 | La entrevista pasa a `/entrevista` y «Envío automático» a `/envio-automatico`. Las direcciones anteriores redirigen | Los enlaces guardados y los de correos siguen valiendo |
| S11 | Los correos de «Avísame» no se guardan hasta confirmar: el enlace lleva el correo cifrado y caduca a las 48 h | Lo que no se guarda no hay que borrarlo, y nadie puede apuntar a otro |
| S12 | Confirmar y darse de baja piden pulsar un botón en la página del enlace | Los antivirus de correo abren los enlaces solos: abrir no puede confirmar ni borrar |
| S13 | La respuesta al pedir el aviso es siempre la misma, esté o no apuntado ese correo | Nadie puede averiguar si otra persona lo pidió |
| S14 | Se cuentan clics, no personas: una vez por plan y carga de página, sin cookie, IP ni identificador | Con D-399 no se puede distinguir a quien pulsa dos días; el panel lo dice con esas palabras |
| S15 | «Avísame» tiene su interruptor (`HORMA_AVISAME`), apagado de fábrica. Apagado, la portada enseña los precios y «Todavía no se vende», sin botón | La portada se publica sin esperar a SES ni a la política |
| S16 | Los precios de la portada van como texto fijo hasta que exista la tabla de la 019; entonces salen de ella | Una sola fuente en cuanto la haya; antes no hay de dónde leerlos |
| S17 | La portada enseña precios aunque las condiciones de uso digan «Hoy Horma no cobra» (RF-19.21) | No se contradicen: la portada dice «Todavía no se vende» junto a cada precio |
| S18 | Cuenta y «Envío automático»: el enlace va encima de «Sesión»; Candidaturas enlaza solo si el envío se activó alguna vez; los ajustes de Entrevista, plegados al final; el correo de la sesión exige que Google lo dé por verificado | T04; son la opción más simple |
| S18 | «Avísame» no entra en el registro de tablas con dueño (RT-22) | No cuelga de una cuenta. A cambio tiene su propia baja, su plazo y su test |
| S19 | El menú enseña el número de «Te toca a ti» solo en Candidaturas | Sustituye parte de lo que daría la línea «Hoy», sin construirla |
| S20 | El repaso de «tú» y masculino genérico toca lo que se ve, no nombres de tablas, rutas ni código | D-396 |

| S21 | La política sube de versión al encender «Avísame», con todo el envío (D-311). Stripe y el correo de ofertas añaden lo suyo después, antes de las cinco personas | Hoy solo Mar tiene cuenta: nadie más tendrá que leer varias versiones |
| S22 | La demo es un bloque de esta spec, no una spec propia | Son las mismas pantallas y se prueba con ellas; una firma en lugar de dos |
| S23 | La demo se sirve en la raíz de una dirección propia, en el mismo alojamiento que el portfolio, y se abre desde un botón de él | Las pantallas usan direcciones desde la raíz (`/ofertas`, `/static/…`). En una subcarpeta habría que reescribirlas todas. El alojamiento se comprueba en T15 |
| S43 | Alojamiento de la demo (comprobado el 25-dic): el portfolio está en Vercel; un segundo proyecto en la misma cuenta, con su dirección `.vercel.app`, no cuesta nada ([límites](https://vercel.com/docs/limits), [dominios](https://vercel.com/docs/domains/working-with-domains)) | Riesgo: el plan gratuito es para uso «personal or non-commercial» ([condiciones](https://vercel.com/legal/terms), apartado 4). Se decide al publicar (T16) |
| S44 | La demo no descarga PDF ni abre enlaces de fuera o páginas legales: lo dice en pantalla | Un PDF generado no se puede revisar como texto (RF-21.68b) y el CV ya se ve en la candidatura |
| S45 | T11 va antes que T09, así que el apartado «Precios» de la portada (RF-21.47) sale ya con T11; T09 lo recoloca | Los botones de «Avísame» van junto a cada precio |
| S46 | El clic se cuenta una vez por plan y carga de página | RF-21.49 cuenta «por plan» |
| S24 | Pulsar algo que guarda («Preparar candidatura», «Descartar») enseña «En la demo no se guarda nada» y, si lo hay, dónde ver el resultado ya hecho | Simular cada acción sería construir otra Horma |
| S25 | Con «Avísame» apagado, la baja sigue funcionando; lo demás responde 404 | El enlace de borrado no caduca (RF-21.53): quien dejó su correo puede borrarlo siempre |
| S26 | El tope de un correo al día por dirección vive en memoria: se reinicia al desplegar. El total de 100 al día, no | Guardar la dirección o su huella antes de confirmar iría contra «no guardar la dirección» (RF-21.51) |
| S27 | La segunda pestaña de Perfil se llama «Documentos», en lugar de «Tu CV y documentos» | Es el nombre de RF-21.17 y las tres caben a 320 px |
| S28 | Además de las etiquetas de RF-21.19, salen «Falta», «Una duda», «CV largo», «Sin contacto» y «Entrevista» | Son etiquetas internas como las otras: la frase ya dice qué hay que hacer |
| S29 | Las frases de las tareas se escriben en `perfil.js` | El servidor no cambia; solo cambia cómo se dicen |
| S30 | `/perfil/tu-perfil` redirige a `/perfil` | La primera pestaña es `/perfil`: una sola dirección por vista |
| S31 | `test_s20_t09_menu_de_vistas.py` se borra | Probaba el menú que las pestañas sustituyen |
| S32 | En «Sube tu CV» no se anuncia el límite de 5 archivos; quien elige más lo lee en el aviso de error y no se sube ninguno | RF-21.20 deja título, nombre, archivo y botón; en «Documentos» sigue escrito |
| S33 | «Los filtros puestos que esconden ofertas», con «Quitar», son los de la lista: compatibilidad, «Añadidas por mí» y «Empleo público». Los de «Qué buscas» se cuentan en su sección | Se quitan al momento; quitar uno de «Qué buscas» volvería a buscar y puntuar |
| S34 | La tarjeta solo enseña la fecha de publicación; sin ella, ni la de alta ni «No consta» | RF-21.27: lo que la oferta no dice no ocupa sitio |
| S35 | La tarjeta no lleva la etiqueta de puesto ni de nivel | RF-21.27 cierra lo que lleva |
| S36 | «Guardar», en «Más», es «Guardar oferta» (RF-17.21) y solo sale cuando el botón de color no guarda ya y se puede guardar: en el gratuito sin paquete | No hay marcador nuevo (S6); con margen no hay nada que guardar |
| S37 | «Sin carta, solo el CV» se pregunta en una ventana al pulsar «Preparar», «Preparar mañana», «Guardar oferta» o «Envíala por mí» sin candidatura | RF-21.31; es la única vez que se puede elegir |
| S38 | «Cerca de 5.000» son los últimos 500 caracteres: el contador sale a partir de 4.500 | RF-21.36 no da cifra |
| S39 | La conversación sigue el orden en que se guardaron las respuestas e incluye «Contar algo más» y las ideas de logros; el texto entero se lee con «Editar» | Es lo que antes listaba «Tus respuestas» |
| S40 | «¿Te cuesta empezar?» y el nombre de la parte («Tu trayectoria»…) se quitan | Los chips se explican solos y RF-21.34 deja solo «Pregunta 3 de 11» |
| S41 | «No se pudo preparar» cae en «Te toca», con «Reintentar», y cuenta en el número del menú. En espera y guardadas, en «En marcha»; la entrevista, en «Enviadas» | RF-21.41 no los nombra; solo tú puedes reintentar |
| S42 | Sin chip pulsado se ve todo, por grupos; pulsado otra vez, se quita. «Pausar» sale de la línea del envío; «Reanudar» solo aparece si está en pausa | «Una sola lista» (RF-21.40) y una línea (RF-21.42) |
| S48 | La cabecera de la portada no lleva botón de entrar: quedan el de arriba, con la frase y la imagen, y el de «Cómo empezar» | Cada botón lleva su línea «Al entrar aceptas…» (RF-21.46) |
| S49 | Las tres garantías son «Sin inventar», «Tú decides» y «Ofertas revisadas»; la privacidad, «Puedes descargar tus datos o borrar tu cuenta cuando quieras» | Solo dicen lo que Horma ya hace |
| S50 | RF-21.6: con un editor o un aviso con su botón abierto, ese lleva el color y la acción de la pantalla pasa a gris; en Candidaturas, solo el primero. No cuentan Admin (RF-21.8) ni los dos «Continuar con Google» de la portada, que no se ven a la vez | Es la regla ya firmada; Mar dio la portada por buena (D-432) |
| S51 | T12: «abrir la venta» es `HORMA_COBRO_MODO=real` (en `prueba` solo compran los administradores). El aviso no depende de `HORMA_AVISAME`. Cada fila se marca antes de enviar, se envía detrás de la respuesta y al primer fallo se para; volver a pulsar sigue con las no intentadas | Al abrir, «Avísame» se apagará; así un correo caído no gasta la lista y nada se envía dos veces (RF-21.54) |

## Comprobado sobre el correo (23-dic)

- **SES ya puede escribir a cualquiera.** Amazon concedió el acceso de producción el 9-dic, solo en Irlanda
  (`eu-west-1`). Con él basta verificar el dominio que envía; el destinatario no hace falta
  ([documentación de AWS](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html)).
- **Lo que hoy lo impide es Horma:** `canales/guardia.py` solo deja escribir a `HORMA_CORREOS_PRUEBA` mientras
  `HORMA_ENVIO_MODO` no sea `real` (RT-20). Hace falta una excepción acotada, como las de RF-19.13 y RF-15.34.
- **Falta configurar (26 y 27-dic, con Mar):** el usuario de AWS con permiso solo para enviar desde
  `avisos@hormajobs.com`, sus claves y `HORMA_BUZON=ses` en el servidor, el aviso de rebotes y quejas (SNS) y una
  prueba real. AWS da direcciones de prueba que no dañan la reputación
  ([simulador](https://docs.aws.amazon.com/ses/latest/dg/send-an-email-from-console.html)).
- **La confirmación por correo es la práctica que AWS recomienda**
  ([buenas prácticas](https://docs.aws.amazon.com/ses/latest/dg/best-practices.html)).
- **Riesgo:** en la solicitud se describieron avisos de servicio a usuarios registrados, sin marketing. El aviso de
  venta es un correo único y pedido, pero va a quien no tiene cuenta. AWS clasifica la cuenta por lo que es la mayoría
  del correo y no dice qué pasa si cambia. Recomendación: contarlo en el mismo caso de soporte el 26-dic, antes de
  encender.

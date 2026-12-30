---
type: spec
title: Cobro y condiciones de uso — Spec funcional
description: Requisitos en notación EARS de la spec 019 (paso 8b del PRD). Cobro del pase y del paquete con pago único en Stripe Checkout, apagado de fábrica y con un modo de prueba solo para administradoras; precios con IVA cambiables en Admin; los botones de compra en los huecos que deja la 017; pantalla antes de pagar con dos casillas sin marcar (F25, que corrige la casilla única del PRD); activación por el aviso firmado de Stripe; correo de confirmación, factura simplificada y aviso de tres días antes de acabar el pase; «Tus compras» en Cuenta con «Desistir del contrato aquí» (Real Decreto-ley 44/2026) y devolución proporcional; y condiciones de uso publicadas con el aviso de D-284. D-284, D-286 a D-288, D-406, D-297, D-330, D-334 y D-341.
tags: [spec, cobro, stripe, desistimiento, condiciones, consumo]
status: active
sources: [./clarifications.md, ../prd.md, ../constitution.md, ../system.md, ../015-privacidad-cuenta/spec.md, ../017-gasto-usuaria/spec.md, ../020-perfil-cuenta/spec.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Cobro y condiciones de uso — Especificación

**PRD:** paso 8b · RF-018 y RF-019 · completa US-006 (el pase y el paquete, comprados), sin historia nueva · NFR-04,
NFR-09, NFR-10 · RES-04 y RES-09 · DEP-04 y DEP-10. Completa RF-17.1b, 17.1c, 17.11b, 17.16, 17.16b y 17.17 (spec
017: los botones que deja ocultos); cambia RF-15.19 y amplía RF-15.21 y RF-15.22 (spec 015); añade un apartado a
«Cuenta» (RF-20.25, spec 020); matiza RT-20 (`system.md`). Decisiones: D-284, D-286 a D-288, D-406, D-297, D-330, D-334,
D-341 y D-361. Evidencia: F8 (apartados 6 a 8) y F25 (apartado 2.4), documentos de trabajo fuera del repo. Supuestos:
[clarifications.md](./clarifications.md).

## Contexto
La spec 017 deja a cada usuaria en el plan gratuito o con un pase, con un paquete de 5 candidaturas que no caduca, y
deja ocultos los botones de compra: hoy el pase solo llega por un código de la administradora. Esta spec construye el
cobro, apagado, para que el día del «sí» legal solo quede encenderlo: Stripe Checkout con pago único, lo que pide la
ley de consumo antes y después de pagar, el desistimiento en línea y la factura. Y publica las condiciones de uso, que
hacen falta desde la primera usuaria del paso 9 aunque Horma aún no cobre.

⚠️ Un cobro real no se deshace solo: se devuelve. Encender el cobro (`real`) es una decisión de Mar, con el «sí» del
abogado (DEP-04), los trámites previos y la cuenta de Stripe verificada (DEP-10).

## Requisitos (EARS)

### P · Modo y precios (RF-018; D-286, D-288, D-297)
- **RF-19.1** El cobro DEBERÁ tener tres modos, por el ajuste del servidor `HORMA_COBRO_MODO`:
  - `apagado` (de fábrica): como la 017; `compra` es nulo, ningún botón de compra se ve, el pase solo llega por código
    y las rutas de compra responden 404;
  - `prueba`: Stripe en modo de prueba; los botones y las rutas, SOLO para las administradoras (`HORMA_ADMINS`); para
    las demás, como `apagado`;
  - `real`: Stripe en modo real, para todas.

  La API NO DEBERÁ arrancar en `real` con una clave de prueba, sin el secreto del aviso de Stripe o sin los datos de la
  responsable (RF-15.21), ni en `prueba` con una clave real; el registro DEBERÁ decir qué falta.
- **RF-19.2** La administradora DEBERÁ poder cambiar los precios en Admin › Costes, bloque «Precios», y volver al de
  fábrica, sin código ni reinicio (como RF-17.2): pase, 12,99 €, y paquete, 3,99 €, con IVA (D-286, D-288, D-406). Un precio
  nuevo DEBERÁ valer para la compra siguiente, nunca para una hecha.
- **RF-19.3** Todo precio que vea la usuaria DEBERÁ ser el total con IVA, con «IVA incluido» al menos una vez en cada
  pantalla de compra (arts. 20.1 c y 60.2 c). Horma DEBERÁ vender en euros, con Checkout en español; las condiciones
  dicen que se ofrece en España (D-286, S11).

### C · Comprar (RF-018; F8, apartados 7 y 8; F25, 2.4)
- **RF-19.4** *(Completa RF-17.11b, 17.16, 17.16b y 17.17.)* CUANDO el cobro esté encendido para ella (RF-19.1),
  `GET /api/uso` DEBERÁ devolver en `compra` los productos que le tocan, con su texto y su precio de Admin, y las
  pantallas DEBERÁN pintarlos en los huecos que deja la 017, primero, antes de «Guardar oferta»:
  - con pase y sin candidaturas, o sin margen del periodo: «Añadir 5 candidaturas · 3,99 €»;
  - sin pase ni saldo de paquete, en «Preparar candidatura» y en las ofertas sin puntuar del gratuito: «5
    candidaturas · 3,99 €» y «Pase de 30 días · 12,99 €», por este orden.

  Cada botón DEBERÁ llevar a la pantalla antes de pagar de su producto. Ninguna compra DEBERÁ hacerse sin que ella la
  pida con su botón (art. 60 bis).
- **RF-19.5** *(Antes de pagar; sustituye la casilla única del PRD por las dos de F25.)* La pantalla `/comprar/pase` o
  `/comprar/paquete` DEBERÁ tener, de arriba abajo:
  1. lo que compra, con los valores de Admin y de la 017:
     - pase: «Pase de 30 días: 20 candidaturas. 12,99 €, IVA incluido. Un solo pago: no se renueva. Puedes desistir en
       14 días.»; con un pase en vigor, además: «Empieza el 7 de enero, cuando acabe el que tienes.»;
     - paquete: «5 candidaturas que no caducan. 3,99 €, IVA incluido. Un solo pago. Puedes desistir en 14 días.»;
  2. «Pagas por los CV y las cartas que preparamos. Ver las ofertas es gratis siempre.» (F8, apartado 7);
  3. dos casillas, sin marcar, cada una con su texto en el del cuerpo (RF-20.2):
     - «Quiero empezar a usarlo ahora, sin esperar 14 días.»;
     - «Sé que, si desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un paquete gastado
       entero.»;
  4. «Al continuar aceptas las [condiciones de uso](/condiciones).»;
  5. el primario «Ir al pago», desactivado MIENTRAS falte alguna casilla, con «Para empezar ya, marca las dos
     casillas.» bajo él, y el secundario «Volver».

  La API NO DEBERÁ crear la compra SI no llegan las dos casillas marcadas (D-341).
- **RF-19.6** CUANDO pulse «Ir al pago», Horma DEBERÁ crear la compra, pendiente, con el producto, el importe de Admin,
  el texto y la versión de las dos casillas y la versión de las condiciones que vio, y llevarla a Stripe Checkout
  alojado (S3): pago único en euros, en español, con el botón final «Pagar 12,99 €» (`submit_type = pay`; art. 98.2),
  con los métodos activados en el panel de Stripe (tarjeta y, cuando Stripe lo apruebe, Bizum; S6) y que caduca a los 30
  minutos. El importe DEBERÁ salir del servidor, nunca de la página. A Stripe solo DEBERÁ ir un identificador opaco de
  la compra (S7). Crear compras DEBERÁ exigir CSRF y tener límite de ritmo por usuaria (RF-4.6d).
- **RF-19.7** CUANDO Stripe confirme el pago (aviso firmado: sesión completada y pagada, o pago diferido aceptado),
  Horma DEBERÁ marcar la compra pagada y activar el pase (RF-17.1b, origen `compra`; encadenado si hay otro en vigor) o
  sumar el paquete (RF-17.1c), en la misma transacción y una sola vez, aunque el aviso llegue repetido o fuera de
  orden. SI la firma no vale, DEBERÁ responder 400 sin tocar nada. SI el importe o la moneda no coinciden con la
  compra, NO DEBERÁ activar nada y DEBERÁ crear una alerta (RF-4.7b), sin identificadores.
- **RF-19.8** CUANDO vuelva de Stripe, Horma DEBERÁ consultar la sesión a Stripe y, SI está pagada, activar como en
  RF-19.7 (S8) y decir «Ya tienes tu pase: 20 candidaturas hasta el 7 de enero.» (texto de RF-17.24c) o «Ya tienes 5
  candidaturas más. No caducan.», con «Ir a Candidaturas». MIENTRAS no esté confirmada: «Estamos confirmando tu pago…».
  SI cancela, falla o caduca: «No se ha cobrado nada.», con «Volver». Una compra pendiente DEBERÁ pasar a caducada al
  caducar su sesión.
- **RF-19.9** Horma NUNCA DEBERÁ cobrar sin una compra pedida por ella: sin suscripciones, sin guardar la tarjeta para
  después y sin cliente guardado en Stripe (S12). NUNCA DEBERÁ guardar datos de la tarjeta ni de Bizum; de Stripe,
  solo los identificadores de la sesión, del pago y de la factura.

### F · Confirmación, factura y aviso de fin (arts. 98.7 TRLGDCU y 28 LSSI; RD 1619/2012)
- **RF-19.10** *(D-450.)* CUANDO una compra quede pagada, Horma DEBERÁ enviar al momento a la dirección de su cuenta un
  correo corto, «Tu compra en Horma: pase de 30 días» (o «: 5 candidaturas»), firmado «Horma», sin nombre, NIF ni
  domicilio: lo comprado y hasta cuándo vale, el precio con IVA, «Ver factura» e «Ir a tu cuenta», y que en el PDF
  adjunto tiene los datos de su compra, las condiciones y la información sobre el desistimiento. El PDF, adjunto y no
  un enlace (soporte duradero, arts. 59 bis y 98.7 TRLGDCU), DEBERÁ llevar: quién vende (datos de la responsable,
  RF-15.21), lo comprado, el precio con IVA, la fecha y la hora, el texto de las dos casillas que marcó, la parte del
  pago de las condiciones en esa versión (RF-19.21), cómo desistir (14 días; «Desistir del contrato aquí» en «Cuenta»
  o por correo a la responsable), cuánto se devuelve con un ejemplo (RF-19.17), el modelo de formulario de
  desistimiento (anexo B del TRLGDCU) y el enlace a la factura. SI el PDF no se puede preparar, el correo NO DEBERÁ
  salir sin él: se reintenta y se crea una alerta.
- **RF-19.11** Cada cobro DEBERÁ tener su factura simplificada (RD 1619/2012, art. 4): la crea Stripe con el pago, con
  numeración correlativa, el nombre y el NIF de la responsable, el concepto, el tipo de IVA (21 %, incluido) y el total
  (S9, S10). Horma DEBERÁ guardar su enlace y enseñarlo en el correo y en «Tus compras». ⚖️ Se confirma antes de
  encender.
- **RF-19.12** Tres días antes de acabar un pase comprado, Horma DEBERÁ enviar, una vez por pase: «Tu pase acaba el 7
  de enero. No te cobramos nada más. Si quieres seguir, puedes comprar otro.», con «Comprar otro pase» (a
  `/comprar/pase`) y «No quiero estos avisos», que funciona en un toque y sin entrar (enlace firmado, como RF-15.33).
  NO DEBERÁ enviarlo SI ya tiene otro pase encadenado o SI pidió no recibirlos (S21).
- **RF-19.13** *(Matiza RT-20.)* Los correos del cobro (RF-19.10, 19.12 y 19.16) DEBERÁN ir a la dirección de su
  cuenta. MIENTRAS el cobro no esté en `real`, solo a la lista de pruebas; en `real`, aunque `HORMA_ENVIO_MODO` siga en
  `prueba` (S20). El envío DEBERÁ poder repetirse sin mandar dos veces el mismo correo.

### D · Desistimiento (arts. 102 a 108 y 106 bis TRLGDCU; Real Decreto-ley 44/2026, desde el 25-ene-2027)
- **RF-19.14** *(Amplía RF-20.25.)* «Cuenta» DEBERÁ tener, tras «Esta sesión» y solo si ha comprado algo, el apartado
  «Tus compras»: cada compra pagada con su fecha, lo comprado, el precio, su estado y «Ver la factura». Durante los 14
  días naturales siguientes al pago, cada compra no desistida DEBERÁ tener, a la vista y sin plegar, el botón
  «Desistir del contrato aquí». SI la devolución sería de 0 € (todo usado), en su lugar DEBERÁ decir «Has usado todas
  las candidaturas de esta compra: no hay nada que devolver.» (S16).
- **RF-19.15** CUANDO pulse «Desistir del contrato aquí», Horma DEBERÁ enseñar una pantalla con la compra, lo usado, lo
  que se devuelve y lo que pasa:
  - pase: «Has usado 3 de las 20 candidaturas de este pase. Te devolvemos 11,05 €. Tu pase acaba ahora; todo lo que has
    hecho sigue aquí.»;
  - paquete: «Has usado 2 de las 5 candidaturas de este paquete. Te devolvemos 2,40 €. Las 3 que te quedan de este
    paquete se quitan.»

  con el primario «Confirmar desistimiento» y el secundario «Volver». NO DEBERÁ pedir un motivo.
- **RF-19.16** CUANDO confirme, Horma DEBERÁ, en una transacción: registrar el desistimiento con fecha y hora; acabar
  el pase al momento (uno encadenado detrás empieza entonces, con sus días; S17) o dejar en el paquete solo las usadas
  (S15); y pedir a Stripe la devolución del importe calculado. DEBERÁ enviar al momento el acuse por correo, con la
  fecha y la hora, lo desistido y lo que se devuelve (art. 106 bis). SI Stripe falla, DEBERÁ reintentarlo y, SI a las
  24 h no ha salido, crear una alerta: la devolución DEBERÁ hacerse en 14 días como máximo (art. 107).
- **RF-19.17** Lo devuelto DEBERÁ ser el precio menos lo usado, a precio proporcional y redondeado a su favor (S14):
  cargo = parte entera, en céntimos, de precio × usadas ÷ candidaturas de la compra; devolución = precio − cargo.
  - Pase: usadas = las contadas del pase en su periodo (RF-17.9). Sin empezar o sin ninguna usada, todo.
  - Paquete: el saldo se gasta del paquete más antiguo al más nuevo (S15); usadas = las gastadas de ese paquete.
  - Ejemplos para las condiciones: pase con 3 usadas, 12,99 − 1,94 = 11,05 €; paquete con 2 usadas, 3,99 − 1,59 =
    2,40 €.
- **RF-19.18** CUANDO Stripe avise de una devolución que no pidió Horma (hecha en su panel, por ejemplo tras un
  desistimiento por correo), Horma DEBERÁ anotarla en la compra y acabar el pase o quitar lo que quede del paquete,
  como en RF-19.16, sin enviar otro correo de Horma (S18). CUANDO avise de una disputa, DEBERÁ crear una alerta (S28).
- **RF-19.19** Los códigos de pase (RF-17.24b) NO DEBERÁN tener desistimiento: no son una compra.

### L · Condiciones de uso y textos legales (RF-019; D-284; F25, 2.4)
- **RF-19.20** Horma DEBERÁ publicar las condiciones de uso en `/condiciones`, sin sesión, con versión y fecha, y
  enlazarlas desde la portada, «Cuenta» (enlaces legales), la pantalla antes de pagar y el correo de confirmación.
  DEBERÁN decir, en este orden:
  1. quién presta el servicio (datos de la responsable, de los ajustes del servidor; RF-15.21) y que se ofrece a
     personas de 16 años o más en España;
  2. qué es Horma y qué no: prepara CV, cartas y respuestas con lo que ella da; no es una agencia de colocación ni
     selecciona para empresas; no garantiza un empleo; hasta el paso 10, no envía nada a ninguna empresa;
  3. el aviso de D-284, literal: «Horma redacta con IA (Claude) a partir de tus datos. La ley europea hace que ese
     texto pueda llevar una marca invisible. Revísalo y hazlo tuyo: lo firmas tú.», y, tras él, «No uses Horma ni
     otras herramientas para quitar esa marca.» (F25);
  4. los planes: qué da el gratuito, el pase y el paquete, con los valores de la 017 y «Pagas por los CV y las cartas
     que preparamos. Ver las ofertas es gratis siempre.»;
  5. la parte del pago (RF-19.21);
  6. lo que no se puede hacer: datos que no son suyos, intentar que Horma haga algo distinto de lo que ella pide (las
     instrucciones escondidas no tienen efecto, NFR-03) o usar Horma para otra persona;
  7. borrar la cuenta y qué pasa con el pase y el paquete (RF-19.26);
  8. reclamaciones: al correo de contacto, con respuesta en un mes como máximo (S25);
  9. cambios de las condiciones (versión nueva, que se ve al entrar; RF-19.22) y ley española, con los tribunales de
     su domicilio.
- **RF-19.21** La parte del pago DEBERÁ decir: los precios con IVA; el pago único con Stripe, sin renovación; la
  factura; el desistimiento (14 días, cómo, la cuenta de RF-19.17 con los dos ejemplos y que el paquete gastado entero
  no tiene devolución); y «Si Horma cierra, te devolvemos las candidaturas de paquete sin usar.». SOLO DEBERÁ verse con
  el cobro encendido para quien la lee (RF-19.1); apagado, en su lugar: «Hoy Horma no cobra: el pase llega con un
  código.». Encender el cobro DEBERÁ cambiar la versión de las condiciones (S23).
- **RF-19.22** *(Amplía RF-15.22.)* Horma DEBERÁ registrar qué versión de las condiciones vio cada usuaria y cuándo,
  al entrar y al pagar (en la compra). CUANDO cambie la versión, DEBERÁ enseñarla al entrar, con lo que cambia, antes
  de seguir, en la misma página que la política.
- **RF-19.23** *(Cambia RF-15.19.)* Bajo «Entrar con Google» DEBERÁ decir: «Al entrar aceptas las condiciones de uso y
  la política de privacidad, y confirmas que tienes 16 años o más. De Google solo tomamos un identificador, y tu
  nombre y tu correo para rellenar tu contacto: puedes cambiarlos.», con los dos enlaces.
- **RF-19.24** *(Amplía RF-15.21.)* El aviso legal DEBERÁ tener un punto de contacto (Reglamento de Servicios
  Digitales, arts. 11 y 12): el correo de la responsable, «también para pedirnos que retiremos una oferta». La
  política de privacidad (versión nueva, RF-15.22) y la lista de proveedores DEBERÁN añadir a Stripe: para qué
  (cobrar y facturar), qué recibe (el correo que ella escribe en su página y los datos del pago, nunca su perfil), su
  país, y que el pago y la factura se guardan en Stripe el plazo que exige la ley, también tras borrar la cuenta (S26).

### A · Privacidad y pantallas (RT-22)
- **RF-19.26** La tabla de compras DEBERÁ estar en el registro de tablas con dueña y tener RLS (RT-22): «Descargar mis
  datos» la incluye y «Borrar mi cuenta» la borra (S26). SI al borrar la cuenta tiene un pase en vigor comprado o
  saldo de paquete, la confirmación DEBERÁ decir: «Si borras tu cuenta, pierdes tu pase, activo hasta el 7 de enero, y las 3
  candidaturas que te quedan del paquete. Si compraste hace menos de 14 días, puedes desistir antes en "Tus compras".»
  (S27; D-457). Solo pase: «…pierdes tu pase, activo hasta el 7 de enero.»; solo paquete: «…pierdes las 3 candidaturas
  que te quedan del paquete.»; con una: «la candidatura que te queda».
- **RF-19.27** Solo `horma/web/cobro_stripe.py` DEBERÁ importar el SDK de Stripe (S30), como RT-02 con el modelo.
- **RF-19.28** Las pantallas nuevas (antes de pagar, vuelta de Stripe, desistir y condiciones) DEBERÁN cumplir RF-6.9
  y verse bien a 1280 y 390 px, en claro y en oscuro (NFR-09), sin componente nuevo: casillas, botones y avisos de la
  guía.

### T · Tests (sin red)
- **RF-19.29** Los tests DEBERÁN correr sin red, con el SDK simulado y avisos firmados con un secreto de prueba, y
  cubrir: los tres modos (apagado: `compra` nulo y rutas 404; prueba: solo administradoras; arranque negado con claves
  mezcladas o sin datos); sin las dos casillas no hay compra; el importe sale del servidor; un aviso repetido o fuera de
  orden activa una sola vez; firma mala, 400; importe distinto, nada y alerta; pase encadenado; vuelta de Stripe antes
  del aviso; caducada; la cuenta de RF-19.17 con 0, 1, 3, 19 y 20 usadas y con dos paquetes; los días 14 y 15 del
  plazo; el encadenado que empieza al desistir; la devolución reintentada y su alerta; la devolución hecha en Stripe;
  los correos (confirmación, acuse y aviso de tres días, una vez y con baja); los correos del cobro en `prueba`, solo a
  la lista de pruebas; borrar la cuenta y descargar los datos; las condiciones con y sin la parte del pago y su
  versión vista al entrar y al pagar.

## Fuera de alcance
- Encender el cobro (`real`): con el «sí» del abogado (DEP-04, con el dosier de F25: textos de RF-19.5, 19.10, 19.14 a
  19.17 y 19.20 a 19.21, y si cobrar la compatibilidad completa es intermediación, D-287), los trámites previos, la
  cuenta de Stripe verificada, Bizum pedido en su panel (S6) y la factura confirmada (DEP-10). Lo decide Mar.
- Suscripción que se renueva, pase de 90 días y casilla «renovar cada mes» (F8, apartado 8): más adelante, con datos.
- «Ventas del mes» en Admin (D-361; era RF-19.25): los ingresos y cada compra se ven en el panel de Stripe y los costes,
  en Admin. Se puede añadir más adelante.
- Vender fuera de España, Stripe Tax y la ventanilla única del IVA (S11).
- Veri\*factu: lo resuelve la factura de Stripe (S9).
- Revisar precio, cupo y topes (D-286): con el coste medido, dos semanas de uso real y las cinco personas del paso 9.

## Puerta del paso 8b
1. Tests de RF-19.29 y suite en verde, en la CI sin red.
2. Recorrido en el servidor con el cobro en `prueba`, como administradora: comprar un pase y un paquete con la tarjeta
   de prueba de Stripe (y Bizum de prueba, si Stripe lo ha aprobado); el botón final de Stripe dice «Pagar 12,99 €»; llegan
   el correo de confirmación y la factura; «Tus compras» con «Desistir del contrato aquí»; desistir con la cuenta bien
   hecha, el acuse y la devolución en el panel de Stripe; el aviso de tres días con el reloj adelantado. Capturas de
   RF-19.28 a 1280 y 390 px, en claro y en oscuro.
3. Condiciones publicadas en `/condiciones`, sin la parte del pago, y la entrada con su línea nueva.
4. Lote de pruebas de Mar (D-262), en el servidor: lo mismo que el punto 2, y leer las condiciones.

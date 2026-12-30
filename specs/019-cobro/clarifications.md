---
type: clarifications
title: Cobro y condiciones de uso — Aclaraciones
description: Decisiones que sostienen la spec 019 (paso 8b del PRD) — D-284 (aviso de IA en las condiciones), D-286 a D-288 (pase, gratuito y paquete), D-297 (spec propia, construida y apagada), D-330 (del 7 al 14-ene), D-334 (el abogado humano, antes de encender) y D-341 (las dos casillas, obligatorias para pagar) —, los informes F8 (apartados 6 a 8) y F25 (apartado 2.4) como evidencia, lo que F25 corrige del PRD y los supuestos de Opus para lo técnico con una sola salida razonable (D-262).
tags: [clarify, cobro, stripe, consumo, condiciones]
status: active
sources: [../prd.md, ../015-privacidad-cuenta/spec.md, ../017-gasto-usuaria/spec.md, ../020-perfil-cuenta/spec.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Cobro y condiciones de uso — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en los informes F8 y F25 (documentos de trabajo, fuera del repo). Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| D-284 | El aviso de IA va solo en las condiciones de uso, en condicional: «Horma redacta con IA (Claude) a partir de tus datos. La ley europea hace que ese texto pueda llevar una marca invisible. Revísalo y hazlo tuyo: lo firmas tú.» |
| D-286 | Pase de 30 días que no se renueva solo, 9,99 € con IVA, 20 candidaturas. Stripe directo, pago único, solo España → D-406 (pase, 12,99 €) |
| D-287 | Gratis: mirar; para probar con su CV, el paquete. Códigos de pase en Admin. Al abogado antes de cobrar: la compatibilidad completa pasa a ser de pago (Ley 3/2023, art. 42.4) |
| D-288 | Paquete de 5 candidaturas, 3,99 € con IVA; no caduca; cada compra con su botón y su precio, nunca automática (art. 60 bis) |
| D-297 | Spec propia (019, paso 8b): Stripe con tarjeta y Bizum, solo España; condiciones con el aviso de D-284. Se construye con Stripe en modo de prueba y apagado; las condiciones se publican desde el paso 9; el cobro se enciende con el «sí» del abogado, los trámites previos y la cuenta de Stripe verificada |
| D-329, D-330 | «Cuenta» sustituye a Configuración (spec 020, bloque C, 21-dic a 3-ene); la 019 se construye después, del 7 al 14-ene, en el carril A, antes de usuarias |
| D-334 | El informe F25 abre la salida a usuarias; encender el cobro, que no se deshace, pasa antes por una consulta con un abogado humano, con el dosier de F25 (apartado 4) |
| D-336 | Patrón que se reutiliza: casilla aparte, sin marcar, con su texto y su versión registrados (en el CV pasa a ser una pregunta, D-353; aquí siguen las casillas) |
| D-221 | Todo vale con usuarias reales y cobrando: nada de esta spec se deshace al encender |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado; un sobre de gasto por paso |
| D-341 | Las dos casillas de F25, obligatorias para pagar: «Ir al pago» se activa al marcar las dos; el pase empieza al momento y, al desistir en 14 días, se devuelve lo no usado (11-dic, ~18:52) |
| D-361 | Sin «Ventas del mes» en Admin: los ingresos, en Stripe; los costes, en Admin. «Precios» y la alerta de disputa (S28) se quedan (13-dic; cambia S29) |

## Lo que F25 corrige del PRD (gana F25; anotado en el PRD, paso 8b)
| PRD (antes) | F25, apartado 2.4 | Por qué |
|---|---|---|
| Una casilla sin marcar, «Quiero empezar ya» | Dos casillas sin marcar: «Quiero empezar a usarlo ahora, sin esperar 14 días.» y «Sé que, si desisto, pago las candidaturas que ya haya preparado, y que no hay devolución de un paquete gastado entero.» | Para cobrar lo usado hace falta su petición expresa **y** su reconocimiento de que pierde el derecho (arts. 98.8 y 103 a); sin las dos, desiste sin pagar nada (art. 108) |
| «Desistir de esta compra» (Directiva (UE) 2023/2673, sin transponer, según F8) | «Desistir del contrato aquí» → «Confirmar desistimiento» → acuse con fecha y hora en soporte duradero | Ya transpuesta: Real Decreto-ley 44/2026, art. 106 bis, en vigor el 25-ene-2027. Convalidación, sin confirmar |
| Botón «Pagar 9,99 €» en Horma | El botón que obliga a pagar es el último, el de Stripe Checkout, y debe decir «Pagar» (art. 98.2) | Se comprueba en modo de prueba (S4) → D-406 (pase, 12,99 €) |
| — | Devolución proporcional a lo usado (9,99 € × usadas ÷ 20; 0,80 € por candidatura de paquete), con un ejemplo en las condiciones; «Si Horma cierra, te devolvemos las candidaturas de paquete sin usar.»; factura simplificada; correo de reclamaciones con plazo; punto de contacto en el aviso legal | Arts. 102 a 108; RD 1619/2012, art. 4; Reglamento de Servicios Digitales → D-406 (pase, 12,99 €) |
| — | En las condiciones: «No uses Horma ni otras herramientas para quitar esa marca.» (F25, F20-6) | El código de buenas prácticas lo pide a quien firma; barato |

## Supuestos de Opus (D-262)
Cada uno, con la opción que descarta y por qué. ⚖️ = el texto o la regla va al abogado con el dosier antes de encender.

| N.º | Supuesto | Por qué |
|---|---|---|
| S1 | Un ajuste del servidor, `HORMA_COBRO_MODO`: `apagado` (fábrica), `prueba` (claves de prueba de Stripe; botones solo para administradoras) y `real` (RF-19.1) | Encender es un cambio deliberado con secretos nuevos; un interruptor en Admin facilitaría encenderlo sin querer. `prueba` deja a Mar probarlo en el servidor sin que lo vean las cinco personas del paso 9 |
| S2 | En `real`, la API no arranca con claves de prueba, sin el secreto del aviso o sin los datos de la responsable; en `prueba`, no arranca con claves reales (RF-19.1) | Como la entrada abierta (RF-15.1): mezclar claves es el error caro |
| S3 | Stripe Checkout alojado (redirección), no el embebido | El embebido carga el JavaScript de Stripe en las páginas de Horma (rastreo antifraude y su política de cookies); alojado, Horma no carga nada de terceros |
| S4 | La pantalla de Horma acaba en «Ir al pago»; el único «Pagar 9,99 €» es el de Stripe (`submit_type = pay`, en español) | Dos botones «Pagar» seguidos confunden, y el que obliga es el último (art. 98.2) ⚖️ → D-406 (pase, 12,99 €) |
| S5 | El precio va en cada sesión (`price_data`), desde Admin; sin productos ni precios guardados en Stripe | El PRD pide precios cambiables en Admin; así no hay que tocar Stripe al cambiarlos |
| S6 | Métodos de pago: los activados en el panel de Stripe; sin método en el código. Tarjeta, siempre; Bizum, cuando Stripe lo apruebe | Activar o quitar Bizum no pide desplegar. Comprobado por la coordinadora (11-dic): Bizum va en Checkout con pago único, pero se pide en el panel y Stripe lo aprueba; exige DNI o NIE de la autónoma y que la web muestre el número de registro mercantil (por confirmar cómo encaja con una autónoma: si no lo tiene, solo tarjeta); de 0,50 a 5.000 €, solo euros y compradores de España; 1,5 % + 0,25 € |
| S7 | A Stripe solo va un identificador opaco de la compra: ni nombre ni correo de la usuaria. Stripe pide el correo en su página | Minimización (RGPD, art. 5.1 c); escribirlo le cuesta un campo |
| S8 | El pase o el paquete se activan con el aviso firmado de Stripe y también al volver de Stripe, consultando la sesión; una sola vez, por el estado de la compra (RF-19.7, RF-19.8) | Sin esperar al aviso ella ve su pase al momento; con el aviso, se activa aunque cierre la pestaña. Descartada una tabla de avisos procesados: el cambio de estado `pendiente → pagada` ya es idempotente |
| S9 | Factura simplificada creada por Stripe con el pago (`invoice_creation`), con numeración correlativa de la cuenta (prefijo editable), el NIF de la responsable (`account_tax_ids`) e IVA 21 % incluido (RF-19.11). 0,4 % por factura, con tope de 2 USD: 0,04 € en un pase (comprobado por la coordinadora, 11-dic) | Una numeración propia convierte a Horma en programa de facturación (reglamento Veri\*factu). Sin confirmar que las facturas de Checkout no dejen huecos en la serie ni que cumplan el reglamento español: Stripe deja eso a la vendedora. **Pendiente de confirmar antes de encender** ⚖️ |
| S10 | El IVA, con un tipo del 21 % «incluido» creado una vez en Stripe por un guion (`scripts/stripe_preparar.py`); sin Stripe Tax | Precio fijo con IVA y solo España: Stripe Tax cobra por calcular lo que ya se sabe |
| S11 | Sin bloqueo técnico por país: las condiciones dicen que Horma se ofrece en España, el precio va en euros y Checkout, en español | Vender a otro país de la UE tributa allí solo al pasar de 10.000 € al año (F8, 7); bloquear tarjetas por país pide Radar de pago. Se revisa si aparecen ventas de fuera |
| S12 | Sin cliente guardado ni tarjeta para después en Stripe (RF-19.9) | Pago único que no se renueva (D-286, art. 60 bis): guardar la tarjeta no sirve para nada y es un dato más |
| S13 | Desistir devuelve por la API de Stripe al momento, sin que Mar haga nada; si falla, se reintenta y avisa a la administradora (RF-19.16) | El plazo legal es de 14 días (art. 107); a mano, se escapa |
| S14 | Lo usado se cobra proporcional y redondeado a su favor: cargo = parte entera de (precio × usadas ÷ cupo) en céntimos; devolución = precio − cargo. Pase con 1 usada: 9,50 €; paquete con 1 usada: 3,20 € (RF-19.17) | Es la cuenta de F25; redondear a su favor evita discutir un céntimo ⚖️ |
| S15 | El saldo de paquete se gasta del más antiguo al más nuevo; desistir de un paquete deja en él solo las usadas | Hace falta un orden para saber cuántas usó de cada uno; el de compra es el natural. Así el saldo de la 017 sigue siendo una resta |
| S16 | Con la devolución a 0 € (todo usado), no sale «Desistir del contrato aquí», sino «Has usado todas las candidaturas de esta compra: no hay nada que devolver.» (RF-19.14) | Servicio prestado entero con su reconocimiento: sin derecho (art. 103 a) ⚖️ |
| S17 | Desistir de un pase lo acaba al momento; uno encadenado detrás empieza entonces, con sus 30 días | Lo que dice RF-17.1b («empieza cuando acaba ese»), aplicado al fin adelantado |
| S18 | Una devolución hecha a mano en el panel de Stripe (por ejemplo, tras un desistimiento por correo) se refleja en Horma por el aviso `charge.refunded`: acaba el pase o quita el paquete sin usar (RF-19.18) | Mar no tiene que tocar la base; Admin no ve a nadie (RF-15.24) |
| S19 | «Tus compras» va en «Cuenta», justo tras «Esta sesión», y solo si ha comprado algo (RF-19.14) | El botón de desistir debe estar a la vista durante todo el plazo (art. 106 bis); al final de la página se pierde |
| S20 | Los correos del cobro van a la dirección de su cuenta; con el cobro en `real`, salen aunque `HORMA_ENVIO_MODO` siga en `prueba` (matiza RT-20, RF-19.13) | El correo de confirmación es obligatorio (art. 98.7); RT-20 protege a las empresas, no a la compradora. Con el cobro en `prueba`, solo a la lista de pruebas |
| S21 | El aviso de tres días antes de acabar, solo para pases comprados, una vez por pase, sin él si ya tiene otro encadenado y con «No quiero estos avisos» de un toque (RF-19.13) | «Puedes comprar otro» es comunicación comercial a una clienta (LSSI, art. 21.2): vale sin consentimiento previo, con baja en cada correo ⚖️ |
| S22 | Condiciones con su versión y la que vio cada usuaria en `usuarias`, con el mismo mecanismo y la misma página que la política (RF-15.22) | Lo que se acepta al entrar y al pagar debe poder probarse; reutilizar la página de «lo que cambia» evita otra |
| S23 | La parte del pago de las condiciones solo se ve con el cobro encendido; al encender cambia la versión y cada una la ve al entrar (RF-19.21) | El PRD: las condiciones, desde el paso 9; la parte del pago, al encender |
| S24 | Las condiciones se aceptan con la línea de la entrada («Al entrar aceptas…», cambia RF-15.19) y, al pagar, con «Al continuar aceptas las condiciones de uso.» junto a «Ir al pago»; sin casilla propia | Una tercera casilla no añade prueba: la versión vista queda registrada en los dos momentos ⚖️ |
| S25 | Reclamaciones: al correo de contacto de la responsable, con respuesta en un mes como máximo (art. 21.2 TRLGDCU) | F25 pide correo y plazo; el de la ley es el natural ⚖️ |
| S26 | La compra va con la cuenta: «Descargar mis datos» la incluye y «Borrar mi cuenta» la borra; el pago y la factura quedan en Stripe (cuenta de Mar) con su plazo legal, y la política lo dice (RF-19.26) | Guardar las compras de una cuenta borrada pide una tabla aparte y una base legal propia; la obligación de conservar facturas la cumple Stripe por ella ⚖️ |
| S27 | Al borrar la cuenta con pase en vigor o saldo de paquete, la confirmación lo dice y recuerda desistir antes si está en plazo; sin devolución automática (RF-19.26) | No se pierde nada sin saberlo; devolver al borrar duplicaría el desistimiento |
| S28 | Una disputa de un cobro (contracargo) solo crea una alerta; se atiende en el panel de Stripe | Son raras y cada una es distinta; automatizarlas no compensa |
| S29 | Admin no enseña ventas ni compras: los ingresos y cada compra, en el panel de Stripe (D-361) | Stripe ya lo da; y la administradora no ve identificadores en Horma (RF-15.24) |
| S30 | Un solo módulo importa el SDK de Stripe (`horma/web/cobro_stripe.py`), con un simulado para los tests; la CI no sale a la red | Como la puerta única del modelo (RT-02): se prueba sin red y se cambia en un sitio |
| S31 | El SDK oficial `stripe` (dependencia nueva), no llamadas a mano | Verificar la firma del aviso a mano es donde se cuelan los fallos |
| S32 | El texto de las condiciones lo redacta el carril A con el índice de RF-19.20 y Mar lo lee en el lote (T13) | Es un texto en su nombre; el abogado lo revisa antes de encender (D-334) |
| S33 | (23-dic, rama `condiciones`) Las dos columnas de las condiciones en `usuarias` van en su propia migración, `0069_s19_condiciones`; `s19_cobro` (T07) queda sin ellas | T03 se adelanta a T07 |
| S34 | T02 solo lee `HORMA_COBRO_MODO` (`apagado` de fábrica; `prueba`, solo administradores; `real`); las comprobaciones de arranque siguen en T06 | La parte del pago depende del modo |
| S35 | La parte del pago la quita el servidor de la página, no `legal.js` | Con el cobro apagado no hay precios ni en el código de la página, y se prueba sin navegador |
| S36 | Los valores de cada plan salen de Admin; los precios y los dos ejemplos de la parte del pago van escritos hasta que T09 los lea de Admin | Los precios de Admin aún no existen |
| S37 | Solo quien crea la cuenta queda con las condiciones vistas; las cuentas que ya existían las ven antes de seguir | No las aceptaron con la línea de la entrada |
| S38 | (23-dic) Mar aprobó el texto de las condiciones con el cobro apagado, la línea de la entrada y el aviso de lo que cambia («apruebo el texto de las condiciones tal cual»). La parte del pago, con «Tus compras», está escrita y oculta: **sin leer ni aprobar**, la verá antes de encender el cobro | Lo aprobado no se cambia sin volver a preguntarle |
| S39 | (29-dic, T06) Las comprobaciones de arranque del cobro valen en cualquier entorno, no solo en producción; en `real` se exige también `STRIPE_IVA` (RF-19.1, RF-19.11) | Sin el tipo de IVA la factura saldría sin IVA |
| S40 | (29-dic, T13 y T14) «Tus compras» y desistir no pasan por el modo del cobro: lo ya pagado se ve y se desiste aunque el cobro se apague. El plazo cuenta días naturales desde el día del pago (el día 14 vale, el 15 no). Una devolución hecha en el panel de Stripe, de cualquier importe, acaba el pase o quita lo que quede del paquete, sin acuse; la devolución que pide Horma se da por hecha con el mismo aviso. La alerta de una disputa lleva solo el producto y el importe | Lo pagado no puede quedar sin salida legal; sin identificadores en Admin (RF-15.24) |
| S41 | (29-dic, T12, D-450) El correo de confirmación es corto y sin datos personales; lo legal va en un PDF adjunto (fpdf2, ya en el proyecto) con el vendedor de los ajustes. Sin PDF no sale correo: se reintenta y crea la alerta `cobro_pdf` (nuevo valor del `CHECK` de `alertas` en la 0070). En muestras, capturas y tests el vendedor es inventado; en `real` el arranque sigue pidiendo los datos del vendedor, sin sustituirlos por «Horma». El acuse y el aviso de tres días solo llevan el correo de contacto de la responsable. **Antes de encender:** Mar resuelve con el abogado y la gestoría quién figura como vendedor ⚖️ | Mar no quiere que sus datos personales salgan en el correo; el soporte duradero lo cumple el adjunto |
| S42 | (29-dic, T15) El aviso de tres días no sale con el cobro `apagado`, sin dominio para el enlace de baja ni con la cuenta en baja. El enlace abre `/aviso`, que hace la baja con un `POST` (como RF-15.33); no caduca | No invitar a comprar lo que no se puede, ni escribir sin baja; y los buzones abren solos los enlaces, así que abrir no puede cambiar nada |

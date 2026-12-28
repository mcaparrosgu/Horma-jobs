---
type: clarifications
title: Perfil por vistas, la entrevista y Cuenta — Aclaraciones
description: Decisiones que sostienen la spec 020 (paso 12 del PRD) — D-329 (menú en Perfil, la entrevista como vista y la pestaña «Cuenta»), D-330 (cuándo: las rápidas, ya; lo demás, semanas 3 y 4 del carril A) y D-332 («Terminar por hoy») —, el informe F23 como evidencia y los supuestos de Opus para lo técnico con una sola salida razonable (D-262).
tags: [clarify, frontend, perfil, entrevista, cuenta]
status: active
sources: [../prd.md, ../006-rediseno-2c/spec.md, ../010-simplificacion/spec.md, ../011-aplicacion-autonoma/spec.md, ../015-privacidad-cuenta/spec.md, ../016-entrevista/spec.md]
generated: { at: 2026-12-11 }
verified: { by: human, at: 2026-12-11 }
stale_after: null
---

# Perfil por vistas, la entrevista y Cuenta — Aclaraciones

## Decisiones ya tomadas (no se repreguntan)
Están en `docs/decisiones.md` y en el informe F23 (`Extra Horma jobs/Horma-archivo/limpieza-2026-12-28/investigacion/f23-auditoria-ux.md`, documento de trabajo
fuera del repo). Aquí solo se citan.

| Decisión | Qué dice |
|---|---|
| D-329 | Perfil con menú lateral de vistas (Por hacer, Tu perfil, Tu CV y documentos, Cómo escribes y Tu entrevista, con contadores; en el móvil, lista de apartados con «← Perfil»); la entrevista, vista de Perfil a todo el ancho; cuarta pestaña «Cuenta», con el tema y «Salir» dentro. La navegación principal sigue en pestañas |
| D-330 | Las rápidas, ya (la 2 y la 8, por esta spec); las mejoras 12, 18 y 13, en las semanas 3 y 4 del carril A, antes de usuarias; las medianas 14 a 17 y la 19, tras la prueba con las cinco personas |
| D-332 | «Terminar por hoy» sustituye a «He terminado»: guarda, vuelve a Perfil y rehace «Cómo escribes» si hay respuestas nuevas; la entrevista sigue en curso |
| F23, apartados 3.2, 4, 5 y 7 | La propuesta de cada vista, los textos nuevos y las once rápidas, que esta spec recoge tal cual salvo los supuestos de abajo |
| D-262 | Mar firma un resumen de una página; lo técnico con una sola salida es supuesto anotado; un sobre de gasto por paso |
| D-221 | Todo vale con usuarias reales y cobrando |

## Supuestos de Opus (D-262)
Cada uno, con la opción que descarta y por qué.

| N.º | Supuesto | Por qué |
|---|---|---|
| S1 | «Nunca reutilizar», marcada de fábrica (RF-20.3) | Es lo que hace hoy Horma sin nada marcado; la opción segura en un envío que no se deshace |
| S2 | Sin migración: la columna `reutilizar text[]` (0058) se sigue usando y se lee como en RF-20.3 | Las tres opciones caben en los valores de hoy; una columna nueva no aporta nada |
| S3 | La pregunta, a 21 px con interlineado 1,3, sin tracking negativo y 62 caracteres de ancho (RF-20.1) | Es la talla del título de lista, pero para una frase de dos o tres líneas; el tracking negativo es para titulares |
| S4 | El sueldo no comparable dice lo escrito y «: no podemos compararlo con tu sueldo mínimo» (RF-20.4), no «Paga por horas» | El caso no es solo por horas: también por día, por mes sin pagas o en otra moneda. La frase de F23 sería falsa en esos |
| S5 | «Clasificación» pasa a «Horma te busca ofertas de: familia · nivel», sin el sector | Es el texto de F23; el sector ya se ve en la etiqueta de la familia |
| S6 | El contador de «Tu CV y documentos» es el número de documentos subidos | Es el número de «Documentos subidos (n)» de hoy; no hay otra cifra que contar ahí |
| S7 | Direcciones `/perfil/por-hacer`, `/tu-perfil`, `/documentos`, `/como-escribes` y `/entrevista` (RF-20.7) | Legibles y en español, como `/ofertas` o `/candidaturas` |
| S8 | En «Por hacer», un solo botón por fila; «Dar por visto» va con el aviso, junto a su dato (RF-20.11 y RF-20.12) | F23 pide un botón por fila; el aviso entero sigue a un toque |
| S9 | El aviso de CV largo, con su elección de longitud, va en «Tu CV y documentos» (RF-20.13) | Habla del CV completo; RF-10.5d pide un solo sitio |
| S10 | «Más» de cada documento, con el «Plegable» de la guía (RF-20.16) | Descartado un menú emergente nuevo: un componente más para cuatro botones |
| S11 | «Tus respuestas (n)», plegado al pie de la entrevista en curso (RF-20.18) | F23 lo lleva al final; plegado ahí, se cumple también ver y corregir lo contestado en curso (RF-16.29, 10-dic) |
| S12 | Sin empezar, «Contar algo más» va bajo «Empezar mi entrevista» (RF-20.20) | No hay preguntas con las que compita; así sigue al alcance desde el primer día |
| S13 | «Terminar por hoy» guarda como respuesta lo que haya en el cuadro (RF-20.19) | Descartado un borrador: pide una columna nueva. Lo guardado se corrige en «Tus respuestas» |
| S14 | «Respuestas nuevas» = alguna con fecha posterior a `estilo.analizada_en` (RF-20.19) | La fecha ya existe (0015): sin migración |
| S15 | «Cuenta» empieza por «Esta sesión», con el botón de tema de la rápida 4 y «Salir» (RF-20.25) | Arriba se encuentran sin buscar y lejos de «Borrar mi cuenta». Descartado un selector de tres temas («Como el sistema»): cambia RF-6.1d sin que nadie lo haya pedido |
| S16 | Por debajo de 500 px de alto, la cabecera no va fija (RF-20.27) | F23, X4 (WCAG 1.4.10): con zoom o en horizontal, una cabecera fija deja poco sitio |
| S17 | «Configuración» pasa a «Cuenta» con una regla en RF-20.24, sin reescribir sus 79 menciones en las specs | Las specs cerradas son historia; la regla y las marcas en los RF que cambian bastan |
| S18 | La línea bajo «Borrar esta candidatura»: «Dar por cerrada la guarda en "Cerrada"; borrarla la quita de Horma.» | F23 pide decir la diferencia sin dar el texto; este lo dice en una línea |
| S19 | «Ver una orientación» y «Terminar por hoy», botones de texto (RF-20.18) | F23: un primario, un secundario y el resto de texto |
| S20 | Al cambiar de pregunta, el foco va a la nueva y el avance se anuncia (RF-20.22) | Con una pregunta por pantalla, sin esto el lector de pantalla no sabe que ha cambiado |

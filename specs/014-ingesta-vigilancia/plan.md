---
type: plan
title: ingesta-vigilancia — Plan
description: Cómo se construye la spec 014 (paso 5 del PRD) — arquitectura mínima sobre lo que ya existe, datos, fuentes por tandas, ramas y costes.
tags: [plan, ingesta, fuentes, ritmo, vigia, lugar]
status: active
sources: [./spec.md, ./clarifications.md, ../system.md]
generated: { at: 2026-11-30 }
verified: { by: human, at: 2026-11-30 }
stale_after: null
---

# ingesta-vigilancia — Plan

Cuatro ramas, un PR cada una y en este orden: `ingesta-a` (bloque A), `ingesta-b` (programador, embudo, vigencia,
lotes y fuentes ya probadas), `ingesta-c` (fuentes nuevas, navegador y muestras) e `ingesta-d` (vigía, canales que no
son webs y «Buscar por lugar»). Las tareas, en [tasks.md](./tasks.md).

## Arquitectura (simple primero)

```
Tarea programada de Windows (D-161) → Docker: api, worker, postgres, ingestor
worker: programador (cada 5 min) → ejecuciones vencidas en la cola
ingestor: reclama → un subproceso Scrapy por ejecución (hasta 4 a la vez, sin hosts compartidos)
        → limpiar (RT-19) → filtrar y normalizar lugar → POST /ofertas → fin con embudo y vistas
worker: analizador por lotes, dentro del tope diario → catálogo · cierre de caducadas · vigía (parte de base)
```

- **Lo que ya existe y se reutiliza:** la cola de ejecuciones (`reclamar` con `skip locked`), `POST /ofertas` con su
  deduplicado, el flujo `procesar_oferta` con `analizador-oferta`, `auditor-fuentes`, las alertas de gasto y de
  errores, el panel `/ingesta`, `validar_url` y `seguir_redireccion`.
- **Scrapy (D-136), en vez de seguir con `httpx`:** trae hechos `robots.txt`, la ranura por dominio, `AutoThrottle`,
  los reintentos y las peticiones condicionales; con `httpx` habría que escribirlos y probarlos a mano. Se reutiliza la
  lógica de lectura de la prueba (`Extra Horma jobs\f5-prueba\ingesta`, fuera del repo): URL, selectores y mapeos, no su código de red.
- **Reactor solo de verdad:** la pasada real usa el reactor de Twisted (su descarga HTTP es la estable de Scrapy); los
  tests, el modo sin reactor, que permite varias pasadas por proceso, transporte simulado y reloj falso. En la rama A
  el ingestor lanza las ejecuciones de una en una.
- **Un subproceso por ejecución:** el reactor de Scrapy no se puede reiniciar en el mismo proceso, y así un fallo o una
  fuga de memoria tumba una fuente, no la pasada. Descartado un solo `CrawlerProcess` para todo (un fallo lo para todo)
  y un reactor permanente (más difícil de probar).
- **El programador vive en el worker:** solo la API y el worker escriben en Postgres. Usa `cada_horas` como periodo
  (24 h por defecto) y no lanza dos fuentes que compartan host.
- **Descartado del plan agresivo:** tablas nuevas de rastreo, copia en bruto de cada página, outbox, cientos de
  peticiones a la vez y Common Crawl (veta en su `robots.txt`). Basta con columnas nuevas.
- **Playwright,** en una imagen aparte (`ingestor-navegador`), solo desde la rama `ingesta-c`: Chromium engorda la
  imagen y el PC va justo de memoria. Scrapy no basta en esas webs porque pintan las ofertas con JavaScript. Ese ingestor
  reclama solo las fuentes `navegador` (`?navegador=true`), de una en una.
- **Lotes (D-107):** `horma/llm/lotes.py` envía y recoge lotes de la API de Anthropic; valida cada salida con el
  esquema de siempre (RT-03: si no valida, una llamada normal) y registra cada oferta en `llm_llamadas` (RT-06).

### Módulos

| Módulo | Qué hace |
|---|---|
| `horma/ingesta/api.py` | `ClienteApi`, sale de `horma/ingesta.py`; rutas nuevas de estado, vistas y embudo |
| `horma/ingesta/scrapy_base.py` | Ajustes comunes: `User-Agent`, `ROBOTSTXT_OBEY`, una petición por dominio, pausa, `AutoThrottle` |
| `horma/ingesta/middlewares.py` | Señales de IA (D-104), `Retry-After` (RT-17), parada por 403, captcha o sesión, contador del embudo |
| `horma/ingesta/conectores/` | Un módulo por plataforma; la lista de tablones es dato (`config/tablones/<conector>.json`) |
| `horma/ingesta/limpiar.py` | RT-19: correos, teléfonos y nombres en campos y texto |
| `horma/ingesta/filtro.py` | Embudo por código (RF-14.12) |
| `horma/tools/lugar.py` | Tabla del INE: texto → municipio, provincia y comunidad. Pura, la usan la ingesta y las preferencias |
| `horma/ingesta/navegador.py` | Playwright (rama `ingesta-c`) |
| `horma/ingesta/conectores/apify.py` | Conectores de Apify con tope de resultados y coste |
| `horma/ingesta/vigia.py` | Comprobaciones de red del vigía (`robots.txt`, condiciones, estado de Apify, semillas) |
| `horma/ingesta/pasada.py` | Ejecuta una ejecución (`python -m horma.ingesta`, con el encargo por la entrada estándar: así no hace falta una ruta para pedirlo por id) |
| `horma/web/queue/worker.py` | Programador, lotes, cierre de caducadas y la parte de base del vigía |
| `horma/llm/lotes.py` | API de lotes |

El contrato de `import-linter` no cambia: `horma.ingesta` sigue sin importar `horma.web` ni la base.

### Datos (tres migraciones)

La 0034 (rama `ingesta-a`, D-172) añade a `fuentes` `conector`, `via`, `pausa_s`, `licencia_abierta`, `estado`,
`motivo_estado` y `estado_incremental`; el resto, en T12 (0035).
La 0036 añade `condiciones_url` a `calificaciones_fuente` (RF-14.23).
La 0037 añade los lugares de las preferencias (T48).
La 0038 (rama `ingesta-c`) siembra, inactivas, las fuentes de la tanda 2.

| Tabla | Columnas nuevas |
|---|---|
| `fuentes` | `conector`, `via`, `hosts`, `pausa_s`, `licencia_abierta` (D-104), `extracto`, `empleo_publico`, `estado` (activa, pausada, no apta, aviso) y `motivo_estado`, `estado_incremental` (cursor, `ETag`, `Last-Modified`) |
| `ejecuciones_ingesta` | `completa`, `embudo`, `peticiones`, `coste_usd`; `limite` pasa a opcional y solo frena bucles |
| `ofertas` | `vista_primera`, `vista_ultima`, `ausencias`, `cerrada_en`, `motivo_cierre`, `repetida_de`, `url_candidatura`, `sin_texto_completo`, `empleo_publico`, `municipio_ine`, `provincia_ine`, `comunidad_ine`, `analisis` (pendiente, en lote, hecho), `vigente_hasta`, `lote_id`, `lote_enviado_en` |
| `alertas` | `detalle` (la fuente) y los tipos `ingesta_caida` e `ingesta_pausa` |
| `exclusiones_ingesta` (nueva) | Dominio, motivo y fecha (RF-14.22) |
| `ajustes_sistema` (nueva) | Clave, valor y valor de fábrica: topes de ingesta (3 USD) y de vigía (0,30 USD), antigüedad (60 días) |
| `informes_vigia` (nueva) | Fecha, contenido y coste |

La lista de tablones de Teamtailor (1.078) sale del directorio abierto «ATS Career Page URLs» (CC BY 4.0) y de la
prueba práctica; la de Personio (16), solo de la prueba, porque no hay una lista con licencia clara
(`scripts/generar_tablones.py`).

La tabla del INE va en `horma/assets/ine/` (CSV, generado una vez desde el fichero oficial con un script que se
versiona). Las preferencias ganan `lugares` (texto, tipo y código), con origen «usuaria».

### Vigencia y gasto
- **Vistas:** al cerrar una ejecución completa, el ingestor manda los `id_externo` vistos; el servicio pone
  `vista_ultima`, suma una ausencia a las que faltan y cierra las de 2 ausencias seguidas (RF-14.19). Una ejecución
  incompleta no toca ausencias.
- **Antes de puntuar:** `buscar_ofertas` añade la condición de RF-14.20. **Antes de redactar o enviar:** el worker
  pide la URL con `seguir_redireccion` y `validar_url` en cada salto (RF-14.21); se corrige el hueco de
  `descargar_http`, que sigue redirecciones sin validarlas.
- **Tope:** el gasto del día (llamadas del analizador de catálogo en `llm_llamadas` más `coste_usd` de las ejecuciones
  de Apify) no pasa de `ajustes_sistema`. El worker manda a lote solo lo que cabe; el resto espera.

## Fuentes por tandas

Cada fuente entra con su calificación apta, su fixture y su test (RF-14.23). [L] leído · [E] estimado · [?] sin dato.

| Tanda | Fuentes | Vía | Ofertas de España |
|---|---|---|---|
| A | Himalayas, Jobicy y arbeitnow (portadas a Scrapy); Remotive sale (D-144) | `api` | pocas de España |
| 1 | Teamtailor (todos los tablones, con Leroy Merlin, Sanitas, Dia, Temporing y Sacyr), Workable (fichero global), Personio (todos los tablones), Greenhouse (todas las de su lista) | `feed`, `api` | 4.000-6.000 [E] |
| 1 | Feina Activa, Lanbide (D-103), ECyL (D-104) | `api` (dato abierto) | ~6.400 [L/E] |
| 1 | Imán y Grupo Crit (Bizneo), Eurofirms (1 cada 3 s), SuccessFactors (Meliá, Mapfre, Vithas), Workday, Lidl, McDonald's (1 cada 10 s) | `html`, `sitemap` | ~7.500 [E] |
| 1 | Ananda, solo extracto (D-164; sustituida por D-228: a permiso) | `extracto` | 548 [L] |
| 2 | Michael Page (sin consultor), Adecco (fuera si la ficha pide captcha), Gi Group (D-148, D-154) | `html`, `sitemap` | hasta ~7.500 [L/T] |
| 2 | Amavir, Grifols, Hospiten, Cofares, CUN; Telefónica y CaixaBank (SuccessFactors); Lever, Ashby; Manfred; lista LastRound | según plataforma | ~1.000 [E] |
| 2 | Empleo público, aparte: BOE, Andalucía (API), sede de Madrid, BOA | `api` | ~4.000 convocatorias [L] |
| 2 | Extracto tras muestra: SpainJobs.io, Jobgether (D-145), Adzuna (mientras dure su prueba), Jooble (100 peticiones al día) | `extracto` | [?] |
| 3 | SAE y Castilla-La Mancha (D-157): JSON de la página, si no, Playwright; ScrapingBee y Apify, medidos (D-139) | `navegador` | ~910 (T38) |
| 4 | LinkedIn, Indeed e InfoJobs por Apify (D-140, D-143; dos conectores de InfoJobs, D-147); Fantastic.jobs y Hirebase, solo muestra (D-151) | `apify` | lo que quepa en el tope [E] |
| 5 | Telegram público y boletines del buzón del robot (D-150) | `extracto` | [?] |

Fuera: Clece por `canaldeempleo.es` (D-155), Murcia mientras redirija a captcha, Careerjet, Empléate (D-146), RemoteOK y
los portales «con permiso» hasta que contesten que sí.

## La puerta
La cuenta de 7 días empieza al fusionar `ingesta-b` (tanda 1 en marcha). Mientras siguen las ramas `ingesta-c` y
`ingesta-d`, nadie reconstruye Docker durante la ventana de la pasada diaria; si una pasada se rompe por eso, la cuenta
vuelve a empezar.

## Costes
Estimación [E] con 0,0011 USD por oferta analizada (la mitad por lotes) y los precios de Apify leídos en el censo. Cada
gasto real, con su 🛑 y el OK de Mar.

| Qué | Estimación |
|---|---|
| Bloques A, B, C y D, construcción y tests (modelo simulado) | 0 USD |
| 🛑 Primer lote real (100 ofertas) | ~0,06 USD |
| 🛑 Carga inicial de la tanda 1 (15.000-20.000 ofertas), en varios días bajo el tope | 8-11 USD |
| Mantenimiento con lo gratis | ~8 USD al mes |
| 🛑 Muestra de LinkedIn e Indeed (1.000 ofertas cada una) | ~0,5 USD de Apify |
| 🛑 Muestra de InfoJobs, dos conectores (1.000 cada uno) | ~4 USD (D-147) |
| 🛑 Muestra de ScrapingBee y Apify en SAE y Castilla-La Mancha | 0-1 USD [?] |
| 🛑 Playwright en SAE y Castilla-La Mancha | 0 USD; mide minutos y memoria |
| 🛑 Fantastic.jobs y Hirebase | 0 USD (cuentas de prueba que crea Mar) |
| Vigía | hasta 0,30 USD al día |

Sin evals nuevos: no entra ningún agente ni cambia ningún prompt. La regla de D-104 va en código.

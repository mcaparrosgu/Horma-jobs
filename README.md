# Horma

Asistente de búsqueda de empleo con agentes de IA. Recoge ofertas de fuentes revisadas, construye el perfil a partir del CV, recomienda las que encajan explicando por qué y prepara un CV y una carta que la persona aprueba y descarga.

**Estado.** Proyecto final del bootcamp de AI Engineering de Neoland. Está en su propio servidor, en pruebas con mis datos; todavía sin usuarios reales.

**Lo que la hace distinta**

- **No inventa nada.** Cada dato del perfil guarda de dónde sale. Si la oferta pide algo que no consta en el CV, lo avisa.
- **La persona decide.** El proceso se para antes de entregar la candidatura y solo sigue si ella la aprueba.
- **Se mide.** Más de 400 casos de evaluación, con un tope de 1 USD por ejecución. Preparar una candidatura cuesta 0,159 USD de media, medido en 6 candidaturas.
- **Lo que falta, se dice.** En una revisión a ciegas, el recomendador acertó 14 de 20 casos; el mínimo para abrirla es 17.

**Quién hizo qué.** Las ideas son mías; la IA me asesora y yo decido. La arquitectura la decidieron mi profesor del bootcamp y la IA. El código lo escribe Claude Code.

**Tecnología.** Python, FastAPI, PostgreSQL, API de Claude, Docker Compose y GitHub Actions.

## Cómo trabajamos (SDD)

Desarrollo guiado por specs: los artefactos se escriben antes que el código.

**Constitución → Clarify → Spec (EARS) → Plan → Tareas → Implementación (TDD) → Validación → Cambio**

| Artefacto | Qué es |
|---|---|
| `specs/constitution.md` | Principios y líneas rojas |
| `specs/system.md` | Spec de sistema: contrato, arquitectura, RT-01…RT-22 |
| `specs/NNN-<feature>/clarifications.md` | Preguntas del gate de Clarify y sus respuestas |
| `…/spec.md` | Requisitos en notación EARS |
| `…/plan.md` | Arquitectura técnica y contratos |
| `…/tasks.md` | Tareas pequeñas y comprobables |

## Fases

0. **Cimientos** (`000-cimientos`)
1. **Ofertas** (`001-ofertas`)
2. **Perfil y recomendación** (`002-perfil-recomendacion`)
3. **Candidatura y seguimiento** (`003-candidatura`)
4. **Calidad y salida** (spec 004)
5. **Correcciones del profesor** (`005-correcciones-profesor`)
6. **Rediseño visual 2c «Editorial»** (`006-rediseno-2c`)
7. **Ajustes de pantalla** (`007-ajustes-pantalla`)
8. **Portada y ofertas** (`008-portada-ofertas`)
9. **CV maestro y entrevista** (`009-cv-maestro-entrevista`; la entrevista, en la spec 016: «Tu entrevista» en Perfil, con respuestas por escrito o dictadas que Horma usa en tus CV y cartas)
10. **Simplificación** (`010-simplificacion`; sustituye requisitos de las specs 002, 003, 005, 008 y 009)

Cada fase se cierra con sus evals en verde. Estado de cada una: [`specs/index.md`](./specs/index.md).

## Añadir un feature

1. Crear `specs/NNN-<feature>/` (prefijo numérico incremental + slug).
2. Pasar por el gate de Clarify (`clarifications.md`).
3. Spec (EARS) → Plan → Tareas.

## OKF

Las specs son markdown con frontmatter YAML (Open Knowledge Format).

| Campo | Significado |
|---|---|
| `type` | Clase de documento (`spec`, `plan`, `tasks`…) |
| `title`, `description` | Texto legible |
| `tags` | Etiquetas |
| `status` | `draft` · `active` · `verified` · `deprecated` |
| `sources` | Documentos u orígenes de los que deriva |
| `generated` | Quién y cuándo lo creó |
| `verified` | Quién y cuándo lo confirmó (`null` hasta que una persona lo haga) |
| `stale_after` | Caducidad (o `null`) |

## Puesta en marcha

1. `cp .env.example .env` y rellenar: contraseñas de Postgres (`POSTGRES_PASSWORD`, `HORMA_MIGRADOR_PASSWORD`, `HORMA_APP_PASSWORD`), las dos URL de base de datos, `SESSION_SECRET`, `ANTHROPIC_API_KEY` y las credenciales de Google OAuth (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`; URI de redirección `http://localhost:8000/auth/google/callback`). Sin las de Google la web arranca, pero nadie puede entrar.
2. `uv sync`
3. `docker compose up -d postgres` (Postgres local en el puerto 5434; Neon queda fuera de la fase 0).
4. `uv run alembic upgrade head` (migraciones con el rol `horma_migrador`).
5. `docker compose up -d --build` levanta también la API (http://localhost:8000) y el worker.
   Si un antivirus intercepta el TLS y el build da `UnknownIssuer`: copia `docker-compose.override.example.yml` a `docker-compose.override.yml` y deja el certificado raíz del antivirus (PEM) en `.ca-local/ca.crt`; ambos están ignorados por git y el certificado no queda en la imagen.
6. `uv run pytest` (los tests de base de datos necesitan el paso 3), `uv run ruff check .` y `uv run lint-imports`.
   Pantallas a 390 y 1280 px, en claro y oscuro: con la app levantada (paso 5), `node tests/capturas.js` (necesita
   Node, Chrome y Playwright en la caché de `npx`; usa el puerto 8010 y datos inventados que borra al acabar).
   Demo pública: `node tests/demo.js` la genera en `demo-publica/` con una Horma desechable (no usa tu `.env` ni tu base).

### Varios entornos a la vez (D-260)

`main` usa los valores por defecto (API en el 8000, Postgres en el 5434). Cada carril de trabajo vive en su
worktree (`.claude/worktrees/carril-a`, `carril-b`) con su `.env` (copia del de `main`), su `.venv` (`uv sync`) y su
proyecto de Compose, que le da base y volúmenes propios. Lo que cambia en su `.env`:

| Carril | `COMPOSE_PROJECT_NAME` | `API_PORT` | `POSTGRES_PORT` (y las dos URL de base) | `CAPTURAS_PUERTO` |
|---|---|---|---|---|
| main | `horma-jobs` (por defecto) | 8000 | 5434 | 8010 |
| A · producto | `horma-carril-a` | 8100 | 5435 | 8110 |
| B · plataforma e ingesta | `horma-carril-b` | 8101 | 5436 | 8111 |

Además, `HORMA_API_URL` y `GOOGLE_REDIRECT_URI` con el puerto del carril, y `HORMA_CLAVE_INGESTA` vacía hasta
crear una clave en la base del carril. Después: `docker compose up -d --build postgres api` y
`uv run alembic upgrade head`, como en la puesta en marcha.

### Administración, fuentes e ingesta

1. Entra en la web y mira tu identificador de Google (`sub`) en `/api/yo`. Ponlo en
   `HORMA_ADMINS` del `.env` y reinicia la API. Ya verás la pestaña «Admin» (Ingesta · Catálogo · Costes).
2. En `/ingesta`, califica la web de la fuente (p. ej. `https://www.arbeitnow.com`). Solo una
   calificación APTA permite activarla.
3. Crea una clave de alcance `ingesta`, cópiala (solo se enseña una vez) en `HORMA_CLAVE_INGESTA`
   y arranca el ingestor: `docker compose --profile ingesta up -d`. El ingestor no tiene
   credenciales de la base de datos.
4. Lanza la ingesta desde el dashboard o con `uv run horma ingestar arbeitnow --limite 20`. Con el worker en marcha,
   las fuentes activas se ingieren solas cada `cada_horas` y sus ofertas se analizan por lotes, bajo el tope diario
   de «Ajustes».

### Perfil y ofertas

1. Los CV subidos viven en el volumen `horma_archivos`, montado solo en la API.
2. Entra en la web: en `/perfil` subes tu CV (PDF, DOCX o Markdown) y respondes lo que
   falte; en `/ofertas`, en «Qué buscas», eliges los filtros (grupos de más de 2 casillas con «Seleccionar todo» y «Quitar selección») y ves las ofertas con su nota. En «Lugares» puedes sumar municipios, provincias, comunidades,
   países, remoto y las comarcas de Cataluña (spec 014).
3. Para probarlo sin web: `horma flujo correr perfilar` y `horma recomendar` (ver Consola).
4. Puerta de salida: `horma eval correr perfil` y `recomendacion` con el modelo real
   (tope de 1 USD por ejecución).

### Candidaturas

1. En `/ofertas`, «Preparar candidatura» crea la candidatura (si la oferta ya tuvo una cerrada, avisa y pide
   confirmar); el worker parte del CV maestro, sin CV base (RF-10.3), y redacta CV y carta. En `/candidaturas`
   las ves por estado: revisas, editas, apruebas, descargas los PDF y sigues el proceso (enviada, entrevista,
   cerrada).
2. Para probarlo sin web: `horma flujo correr candidatura` (ver Consola).
3. Puerta de salida: `horma eval correr cv` con el modelo real (tope de 1 USD, solo de construcción).

### Pausa, calidad y salida (despliegue local; servidor propio, en el paso 11)
1. El worker prepara CV y carta y se para antes de `entregar`; al aprobar se reanuda con el texto aprobado y los
   PDF quedan fijos. No hay puntos de control: una preparación que se corta empieza de cero (RF-10.19).
2. Web instalable (PWA): manifest, iconos y `/sw.js` (guarda solo `/static/*`, nunca `/api/*`) y una
   página «Sin conexión». `/salud` responde sin datos.
3. Límites de ritmo por minuto en `.env`: `LIMITE_LOGIN_POR_MINUTO` (por IP), `LIMITE_CV_POR_MINUTO` y
   `LIMITE_CANDIDATURAS_POR_MINUTO` (por usuario; crear y reintentar comparten contador). Al pasarse, 429.
4. Perfil de producción: copia `.env.produccion.example` a `.env.produccion`, rellénalo y ejecuta
   `docker compose --env-file .env.produccion -f docker-compose.yml -f docker-compose.prod.yml up -d`.
   Solo Caddy publica puertos (80 y 443, HTTPS); con `HORMA_DOMINIO=localhost` usa su CA interna. Con
   `APP_ENV=produccion` salen HSTS y `Permissions-Policy` y la API no arranca con secretos cortos, vacíos
   o de ejemplo, ni con `GOOGLE_REDIRECT_URI` sin https.
5. Observabilidad: `/costes` (solo `HORMA_ADMINS`) muestra coste y errores por día, agente y modelo, sin datos
   personales. Las alertas (`ALERTA_GASTO_DIA_USD`, `ALERTA_TASA_ERRORES`, `ALERTA_MIN_LLAMADAS`,
   `ALERTA_INTERVALO_MIN`) salen en `/costes`, en el log y, con `SMTP_HOST`, `SMTP_*` y `ALERTAS_CORREO`, por
   correo. `LOG_LEVEL` se aplica en la API y el worker.
6. Guardarraíles: la entrada se vigila por código (marca, no bloquea) y el set `evals/red-teaming/` tiene como meta
   el 100 %; para abrir a usuarios, como mínimo, 100 % en lo grave y 95 % en marcar y anotar la trampa (PRD, paso 9;
   D-294). La revisión de cada prompt frente a las líneas rojas está en `docs/revision-lineas-rojas.md`.
7. **Antes de abrir Horma a usuarios reales:** el `matcher` tiene que pasar la puerta del paso 2 del PRD (spec 012;
   estado en el [índice](./specs/index.md)). La recomendación está fuera de `evals-reales`.

### Cobro (spec 019, apagado de fábrica)

1. `HORMA_COBRO_MODO`: `apagado` (nada se vende), `prueba` (solo `HORMA_ADMINS`, con claves de prueba de Stripe) o
   `real`. En `real` la API no arranca sin claves reales, el secreto del aviso, el tipo de IVA y los datos del vendedor.
2. Con la clave de Stripe en `.env`, `uv run python scripts/stripe_preparar.py` crea el tipo de IVA y el aviso web
   y dice qué poner en `STRIPE_IVA` y `STRIPE_SECRETO_AVISO`.
3. Los precios se cambian en Admin › Costes; la portada, las condiciones y los botones leen de ahí.
4. ⚠️ Un cobro real no se deshace solo: se devuelve.

## Consola

- `uv run horma agente listar` · `uv run horma agente correr <agente> --entrada x [--salida y]`
  (con `--simulado --respuesta r.json` no llama al modelo).
- `uv run horma flujo listar` · `uv run horma flujo correr procesar_oferta --entrada oferta.md
  --paso-a-paso --traza .local/trazas/` enseña la entrada y la salida de cada paso y guarda la traza.
- `uv run horma ingestar <fuente> [--limite N] [--en-seco]`: `--en-seco` lee la fuente de
  `config/endpoints.json` y enseña las ofertas normalizadas sin entregarlas.
- `uv run horma fuente calificar <url>`: pide la calificación a la API y espera el veredicto.
- `uv run horma envios medir`: cuenta, sin enviar nada, a qué portal lleva cada oferta del catálogo y cuántas
  exigen cuenta (por `GET /api/admin/envios/medicion`; también en Admin, pestaña «Envíos»).
- `uv run horma flujo correr perfilar --usuaria ana --entrada cv.pdf [--paso-a-paso --traza .local/trazas/]`
  (también `.docx` y `.md`): construye el perfil en local y no guarda nada; `--usuaria` solo
  nombra el CV en la traza.
- `uv run horma recomendar ana --rango 40-100 [--ofertas catalogo.json]`: puntúa el catálogo con el
  perfil de prueba `evals/perfil/perfiles/ana.json` (`--perfil` para otro) y enseña la lista. Sin
  `--ofertas` pide el catálogo común a `GET /api/catalogo` con `HORMA_CLAVE_INGESTA`.
- `uv run horma agente correr extractor-perfil|clasificador-postulante|matcher
  --entrada x.json`: cada agente nuevo por separado.
- `uv run horma flujo correr candidatura --usuaria ana --oferta <id> [--aprobar] [--ofertas catalogo.json]
  [--paso-a-paso --traza .local/trazas/]`: prepara CV y carta en local con el usuario de prueba
  `evals/cv/usuarias/ana` y una oferta del catálogo (sin `--ofertas`, de `GET /api/catalogo`); no guarda nada.
  Se para en la pausa; con `--aprobar` sigue con `entregar` y, con `--traza`, guarda `cv.pdf` y `carta.pdf`.
- `uv run horma agente correr redactor-cv|redactor-carta|juez-candidatura
  --entrada x.json`: los agentes de la fase 3, cada uno por separado.
- `uv run horma eval correr cv`: el eval de la fase 3 (`--simulado` solo prueba el harness).
- **Aparcado (RF-10.11d):** `clasificador-respuesta` (con su flujo y su eval `respuestas`) conserva el código,
  pero la consola avisa de que no se usa y la CI no lo corre. El CV base se borró (RF-10.20b, D-354).
- `uv run horma eval correr ofertas|fuentes` y, de la fase 2, `horma eval correr perfil`,
  `horma eval correr puestos` (`--grabadas --veces 3` repite las respuestas guardadas, sin gasto)
  y `horma eval correr recomendacion` corren los casos de
  `evals/<set>/casos/` y dejan la ejecución en `evals/resultados/`. Con `--simulado` solo prueban
  el harness: no miden el modelo. Sin `--simulado` llaman al modelo real y **gastan saldo de
  Anthropic**; `--tope-coste` (1 USD por defecto) detiene el eval al superarlo y lo deja anotado.
  Los umbrales viven en `evals/umbrales.json` (no se rebajan desde la consola; `cv` exige además
  cobertura ATS media ≥ 0,75).
- CI: `secretos` y `calidad` (tests, estilo y los evals sin llamar al modelo: en simulado, y `puestos` con las
  respuestas grabadas) corren en cada push y PR, y no gastan. `evals-reales` mide el modelo (1 USD por set; `recomendacion` queda fuera hasta mejorar
  el `matcher`) **solo a mano**: Actions → CI → Run workflow con la casilla `con_modelo_real` (~2 USD).
  Reactivarlo antes de abrir a usuarios reales. Un push nuevo cancela la ejecución anterior. `main` está
  protegida: solo se cambia con PR y con `secretos` y `calidad` en verde.
- `uv run horma eval importar-correccion --archivo caso.json`: enseña una corrección del usuario
  (se exporta desde la pantalla de Ofertas) y, solo si confirmas, la copia a
  `evals/recomendacion/casos/`. Nada entra en los evals sin pasar por aquí.

## Git

Sin commits salvo que Mar los pida y sin coautoría de IA (ver `AGENTS.md`).

## Reglas de agentes

Ver [AGENTS.md](./AGENTS.md): única fuente de verdad.

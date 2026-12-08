# Imagen del ingestor con Chromium (RF-14.24), aparte: engorda cientos de MB y solo la usan las fuentes con
# `via = navegador`.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
# Certificado raíz local solo al construir en el PC de Mar (secreto `ca_local`, ver docker/con-ca-local.sh); sin él, igual.
COPY --chmod=755 docker/con-ca-local.sh /usr/local/bin/con-ca-local
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca_local,required=false con-ca-local uv sync --frozen --no-dev --no-install-project --extra navegador
# El instalador de Playwright necesita libatomic1, que la base «slim» no trae; libnss3-tools (certutil), para el certificado local (arranque-navegador.sh).
RUN --mount=type=secret,id=ca_local,required=false con-ca-local sh -c 'apt-get update && apt-get install -y --no-install-recommends libatomic1 libnss3-tools'
RUN --mount=type=secret,id=ca_local,required=false con-ca-local .venv/bin/playwright install --with-deps chromium
COPY horma ./horma
COPY config ./config
COPY alembic.ini ./
RUN --mount=type=secret,id=ca_local,required=false con-ca-local uv sync --frozen --no-dev --extra navegador
ENV PATH="/app/.venv/bin:$PATH"

COPY --chmod=755 docker/arranque-navegador.sh /usr/local/bin/arranque-navegador
RUN useradd --system --create-home horma
USER horma
ENTRYPOINT ["arranque-navegador"]

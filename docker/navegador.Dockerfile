# Imagen del ingestor con Chromium (RF-14.24), aparte: engorda cientos de MB y solo la usan las fuentes con
# `via = navegador`.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --extra navegador
# El instalador de Playwright necesita libatomic1, que la base «slim» no trae.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1
RUN .venv/bin/playwright install --with-deps chromium
COPY horma ./horma
COPY config ./config
COPY alembic.ini ./
RUN uv sync --frozen --no-dev --extra navegador
ENV PATH="/app/.venv/bin:$PATH"

RUN useradd --system --create-home horma
USER horma

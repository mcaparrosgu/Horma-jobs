FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
# Certificado raíz local solo al construir en el PC de Mar (secreto `ca_local`, ver docker/con-ca-local.sh); sin él, igual.
COPY --chmod=755 docker/con-ca-local.sh /usr/local/bin/con-ca-local
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca_local,required=false con-ca-local uv sync --frozen --no-dev --no-install-project
COPY horma ./horma
COPY config ./config
COPY alembic.ini ./
RUN --mount=type=secret,id=ca_local,required=false con-ca-local uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

# Sin root (el mismo usuario para api y worker)
RUN useradd --system --no-create-home horma \
    && mkdir -p /app/data/archivos && chown horma /app/data/archivos
USER horma
EXPOSE 8000

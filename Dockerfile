# syntax=docker/dockerfile:1

FROM python:3.14-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app

# ---------------------------------------------------------------------------
# builder: instala dependências, gera os stubs gRPC e instala o pacote
# ---------------------------------------------------------------------------
FROM base AS builder
RUN python -m venv /opt/venv
COPY pyproject.toml ./
# Dependências primeiro (lidas do pyproject) para aproveitar o cache de camadas.
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['dependencies']))" > /tmp/requirements.txt \
    && pip install -r /tmp/requirements.txt
COPY README.md ./
COPY tools ./tools
COPY src ./src
RUN pip install grpcio-tools==1.86.1 \
    && python tools/generate_grpc.py \
    && pip install --no-deps . \
    && pip uninstall -y grpcio-tools

# ---------------------------------------------------------------------------
# test: roda a suíte sem banco e sem servidores (docker compose run --rm tests)
# ---------------------------------------------------------------------------
FROM builder AS test
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml','rb'))['project']['optional-dependencies']['dev']))" > /tmp/requirements-dev.txt \
    && pip install -r /tmp/requirements-dev.txt
COPY alembic.ini ./
COPY migrations ./migrations
COPY tests ./tests
CMD ["pytest", "-v"]

# ---------------------------------------------------------------------------
# runtime: imagem final enxuta, sem compiladores nem ferramentas de build
# ---------------------------------------------------------------------------
FROM base AS runtime
RUN useradd --create-home --uid 1000 app
COPY --from=builder /opt/venv /opt/venv
COPY alembic.ini ./
COPY migrations ./migrations
USER app
EXPOSE 8000 50051
CMD ["python", "-m", "orders.main"]

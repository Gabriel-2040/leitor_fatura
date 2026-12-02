# ==============================================================================
# Multi-stage Dockerfile para o Aplicativo de Inteligência Financeira (Streamlit)
# ==============================================================================

# Estágio 1: Builder com uv
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Instala ferramentas essenciais de compilação caso alguma dependência exija
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

# Estágio 2: Runner final
FROM python:3.12-slim AS runner

WORKDIR /app

# Instala dependências de runtime mínimas
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Cria usuário não-root para execução segura
RUN useradd -m -u 1000 appuser

# Copia o ambiente virtual criado pelo uv no estágio builder
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv

# Ajusta PATH para usar o .venv do uv
ENV PATH=/app/.venv/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Copia o código da aplicação
COPY --chown=appuser:appuser . .

USER appuser

# Expõe a porta padrão do Streamlit
EXPOSE 8501

# Healthcheck nativo
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]

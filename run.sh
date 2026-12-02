#!/usr/bin/env bash
set -e

# Garante que o uv instalado em ~/.local/bin esteja no PATH
export PATH="$HOME/.local/bin:$PATH"

echo "🚀 Iniciando Inteligência Financeira Pessoal..."

# 1. Garante que migrações e seed estejam atualizados
echo "📦 Verificando banco de dados e migrações..."
PYTHONPATH=. uv run alembic upgrade head 2>/dev/null || true
PYTHONPATH=. uv run python src/core/seed.py 2>/dev/null || true

# 2. Inicia o Streamlit via uv
echo "✨ Subindo interface Streamlit na porta 8501..."
uv run streamlit run app.py --server.port 8501 --server.address 0.0.0.0

FROM ghcr.io/astral-sh/uv:0.14.0 AS gerenciador
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/aplicacao/.venv/bin:$PATH"

WORKDIR /aplicacao
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=gerenciador /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY scripts ./scripts
RUN uv sync --locked --no-dev
RUN useradd --uid 10001 --no-create-home usuario && mkdir -p data artifacts relatorios && chown -R usuario:usuario data artifacts relatorios
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health', timeout=3)"
CMD ["python", "scripts/iniciar_servico.py"]

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    LLM_PROVIDER=gemini \
    DATABASE_PATH=/app/data/support.db

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY eval ./eval

RUN pip install --upgrade pip && pip install .

RUN mkdir -p /app/data /app/eval/results \
    && support-agent-seed

EXPOSE 8080

CMD ["uvicorn", "support_agent.main:app", "--host", "0.0.0.0", "--port", "8080"]

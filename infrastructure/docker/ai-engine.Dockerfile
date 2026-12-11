FROM python:3.11-slim

WORKDIR /app/ai-agent-engine

COPY ai-agent-engine/pyproject.toml /app/ai-agent-engine/pyproject.toml
COPY ai-agent-engine/README.md /app/ai-agent-engine/README.md
COPY ai-agent-engine/src /app/ai-agent-engine/src
COPY ai-agent-engine/tests /app/ai-agent-engine/tests

RUN pip install --no-cache-dir -e .[dev]

ENV PYTHONPATH=/app/ai-agent-engine/src
CMD ["python", "-c", "print('ai-agent-engine container is ready')"]

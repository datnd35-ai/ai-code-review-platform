FROM python:3.11-slim

WORKDIR /app/backend

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir "openai==1.58.1" "langfuse>=5,<6"

COPY backend /app/backend
COPY ai-agent-engine /app/ai-agent-engine

ENV PYTHONPATH=/app/backend:/app/ai-agent-engine/src
CMD ["python", "app/worker.py"]

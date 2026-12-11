FROM python:3.11-slim

WORKDIR /app/backend

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY backend /app/backend
COPY ai-agent-engine /app/ai-agent-engine

ENV PYTHONPATH=/app/backend:/app/ai-agent-engine/src
CMD ["python", "app/worker.py"]

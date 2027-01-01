FROM python:3.12-slim

ARG MENARA_COMMIT_SHA=""

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MENARA_DB_PATH=/app/data/menara_prefa.db \
    MENARA_MAX_SNAPSHOTS=1 \
    MENARA_COMMIT_SHA=${MENARA_COMMIT_SHA}

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && rm -rf /root/.cache/pip

COPY backend ./backend
COPY frontend ./frontend
COPY data/uploads ./data/uploads

RUN mkdir -p /app/data/uploads /app/data/snapshots

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]

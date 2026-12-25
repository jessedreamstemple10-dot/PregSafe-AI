# PregSafe backend — Huawei Cloud (ECS/CCE) or any container platform.
# Build:  docker build -t pregsafe-backend .
# Run:    docker run -p 8000:8000 -e WHATSAPP_PROVIDER=demo pregsafe-backend
FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .

# Reminder persistence on ECS disk (survives restarts; RDS migration path in
# deploy/huawei/README.md). Leave unset/empty for pure in-memory demo mode.
ENV PREGSAFE_SQLITE_PATH=/data/pregsafe.db
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]

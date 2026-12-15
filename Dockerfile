# Builds the whole app (React website + FastAPI back end) into one small server image.
# Online it runs without the AI models: EMBEDDINGS_ENABLED=false, ASR_ENABLED=false.

# ---- 1. build the website ----
FROM node:20-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# ---- 2. the back end, serving the built website ----
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EMBEDDINGS_ENABLED=false \
    ASR_ENABLED=false
COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt
COPY app ./app
COPY db ./db
COPY --from=web /web/dist ./web/dist
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

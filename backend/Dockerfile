# syntax=docker/dockerfile:1

FROM python:3.11-slim AS base
WORKDIR /app

# System deps for lxml / psycopg2-binary wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render (and most PaaS) inject $PORT at runtime; default 8001 for local `docker run`.
ENV PORT=8001
EXPOSE 8001

# Shell form so $PORT expands; -w 1 keeps the ML model loaded once in a single worker
# (several workers would each load their own copy and likely exceed free-tier RAM).
CMD uvicorn api.main:app --host 0.0.0.0 --port ${PORT} --workers 1

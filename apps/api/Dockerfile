FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt /tmp/requirements.txt
COPY packages/ml /tmp/packages/ml

RUN pip install --no-cache-dir -r /tmp/requirements.txt && \
    pip install --no-cache-dir -e /tmp/packages/ml

COPY . /workspace

EXPOSE 8000


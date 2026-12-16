# OpenGen Multi-Modal Generation Framework Dockerfile
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OPENGEN_WORK_DIR=/app/runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libreoffice-writer \
    ffmpeg \
    tesseract-ocr \
    fonts-liberation \
    fonts-dejavu-core \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -u 10001 opengen

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ /app/src/
COPY templates/ /app/templates/

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ".[vision,audio,spreadsheets]" && \
    mkdir -p /app/runtime/data/uploads /app/runtime/output /app/runtime/cache && \
    chown -R opengen:opengen /app

USER opengen
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 CMD curl -fsS http://127.0.0.1:8000/api/v1/health || exit 1

CMD ["uvicorn", "opengen.api.app:app", "--host", "0.0.0.0", "--port", "8000"]

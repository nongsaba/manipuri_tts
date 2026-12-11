FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY manipuri_normalizer ./manipuri_normalizer
COPY api ./api

RUN pip install --no-cache-dir -e . && \
    pip install --no-cache-dir -r api/requirements-api.txt

# Mount or copy your private exported model bundle (model_inference.pth + config.json) to /app/model
ENV MODEL_DIR=/app/model
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn api.server:app --host 0.0.0.0 --port ${PORT}"]

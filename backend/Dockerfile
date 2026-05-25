# Backend Dockerfile
FROM python:3.11-slim

WORKDIR /app

# System dependencies (ffmpeg for Whisper, libsndfile for audio)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application source
COPY app/ ./app/

# Aiven certs (also mounted as a volume at runtime, but copy as fallback)
COPY certs/ ./certs/

# ChromaDB persistence directory
RUN mkdir -p /app/chroma_db

EXPOSE 8000

# Run from /app so that `app.main` resolves and cert paths like certs/ca.pem work
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

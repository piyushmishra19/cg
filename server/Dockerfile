FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UPLOAD_DIR=/app/uploads

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /app/uploads

EXPOSE 8001

# Platforms such as Render/Railway set PORT. init_db is additive (no drop).
CMD ["sh", "-c", "python -m app.db.init_db && uvicorn main:app --host 0.0.0.0 --port ${PORT:-8001}"]

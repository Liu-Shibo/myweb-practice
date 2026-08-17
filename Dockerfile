# Base image: official Python 3.12 (slim variant)
FROM python:3.12-slim

# Don't write .pyc files; keep logs unbuffered for real-time output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Production entrypoint: Gunicorn.
# For local development, override this command with runserver in compose.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60"]

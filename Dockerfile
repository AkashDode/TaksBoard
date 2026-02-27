# ── Stage: Python 3.13 slim base ──────────────────────────

FROM python:3.13-slim


# Prevent .pyc files; force stdout/stderr unbuffered

ENV PYTHONDONTWRITEBYTECODE=1 \

    PYTHONUNBUFFERED=1 \

    DJANGO_SETTINGS_MODULE=blogtask.settings


# Working directory inside the container

WORKDIR /app


# Install system packages (gcc for Pillow)

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*


# Copy requirements first (layer caching optimization)

COPY requirements.txt .

RUN pip install --upgrade pip && \

    pip install --no-cache-dir -r requirements.txt


# Copy all project files

COPY . .


# Create output directories

RUN mkdir -p /app/staticfiles /app/media /app/data


# Collect static files into /app/staticfiles/

RUN python manage.py collectstatic --noinput


# Expose Django's default port

EXPOSE 8000


# Migrate database then start dev server

CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]

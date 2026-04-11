# Use Python 3.14 slim image
FROM python:3.14-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV GDAL_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu/libgdal.so

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        gdal-bin \
        libgdal-dev \
        gettext \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . /app/

# Create and switch to non-root user
RUN adduser --disabled-password --gecos '' appuser
RUN mkdir -p /app/staticfiles /app/media \
    && chown -R appuser:appuser /app
USER appuser

# Default command (will be overridden by docker-compose)
CMD ["celery", "-A", "FreeRealEstate", "worker", "--loglevel=info"]

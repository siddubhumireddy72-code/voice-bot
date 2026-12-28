FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    portaudio19-dev \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create necessary directories
RUN mkdir -p logs recordings \
    && useradd --create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app

# Expose port
EXPOSE 5000

USER appuser

# Run behind a production WSGI server; cloud platforms can provide their own PORT.
CMD ["sh", "-c", "gunicorn --preload --workers ${WEB_CONCURRENCY:-2} --bind 0.0.0.0:${PORT:-5000} --access-logfile - --error-logfile - app:app"]

# Use the full Python image which comes pre-bundled with build-essential, gcc, and database libraries
FROM python:3.11

# Prevent Python from writing pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Establish clear, structured application space
WORKDIR /app

# Create unprivileged system execution user
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

# Copy dependency mappings first to optimize Layer Caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source tree and explicitly set asset ownership
COPY --chown=appuser:appgroup . .

# Generate centralized static asset directory for Nginx/Ingress
RUN mkdir -p /app/staticfiles && \
    chown -R appuser:appgroup /app/staticfiles

# Demote container privilege
USER appuser

# Pre-compile static files for distribution
RUN python manage.py collectstatic --noinput --settings=portal.settings

EXPOSE 8000

# Fire up Gunicorn with dedicated process isolation
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "--threads", "2", "portal.wsgi:application"]

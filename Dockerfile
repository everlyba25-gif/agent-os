FROM python:3.11-slim

# Security: Create a non-root user
RUN groupadd -r agentos && useradd -r -g agentos agentos

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_HOME=/app
# Make the `src` package importable and accept traffic from outside the container
ENV PYTHONPATH=/app
ENV API_HOST=0.0.0.0

# Set work directory
WORKDIR $APP_HOME

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock

# Copy project
COPY . .

# Security: Ensure proper ownership
RUN chown -R agentos:agentos $APP_HOME

# Switch to non-root user
USER agentos

# Expose ports
EXPOSE 8000
EXPOSE 5020

# Run the application
# API only: the interactive CLI needs a terminal. Railway provides PORT.
CMD ["sh", "-c", "exec python src/main.py --api-only --port ${PORT:-8000}"]

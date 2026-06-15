# ==========================================
# Stage 1: Build & Dependency Installation
# ==========================================
FROM python:3.12-alpine AS builder

WORKDIR /app

# Install system dependencies required for building certain Python packages (e.g., GCC for math modules)
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements to leverage Docker caching layers efficiently
COPY requirements.txt .

# Install dependencies into a localized wheelhouse or user directory to copy over cleanly
RUN pip install --no-cache-dir --user -r requirements.txt


# ==========================================
# Stage 2: Final Production Runtime
# ==========================================
FROM python:3.12-alpine AS runner

WORKDIR /app

# Install lightweight runtime dependencies (like libpq for PostgreSQL connectivity)
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed site-packages over from the builder stage securely
COPY --from=builder /root/.local /root/.local
COPY --from=builder /app/requirements.txt .

# Ensure the executable paths point to our copied library directories
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

# Copy the actual application code base matching our feature-flattened file structure
COPY config.py .
COPY main.py .
COPY src/ ./src/

# Security Best Practice: Run the container as a non-root user to safeguard API keys/Broker links
RUN useradd -u 8888 appuser && chown -R appuser:appuser /app
USER appuser

# Default fallback entry point execution (Runs the demo flow)
CMD ["python", "main.py"]

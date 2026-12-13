# syntax=docker/dockerfile:1
FROM python:3.13-slim

# Install uv (fast Python package manager)
RUN apt-get update && apt-get install -y curl && \
    curl -LsSf https://astral.sh/uv/install.sh | sh && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy project files
COPY . /app

# Install dependencies using uv
RUN /root/.cargo/bin/uv sync --frozen

# Expose default port (if needed)
EXPOSE 8000

# Default command (adjust as needed for your app entrypoint)
CMD ["python", "-m", "tflow"]

# Use official Python 3.10 slim image for a smaller footprint
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data \
    OUTPUT_DIR=/app/output \
    CHROMA_DB_DIR=/app/chroma_db

# Install system dependencies (required for some scientific computing/image processing packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Ensure output directories exist with correct permissions
RUN mkdir -p /app/data /app/output/charts /app/chroma_db

# Expose the API port
EXPOSE 8000

# Command to run the FastAPI application
CMD ["python", "api.py"]

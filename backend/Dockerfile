FROM python:3.11-slim

# Install ffmpeg & dependencies
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg netcat-traditional && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create storage directories
RUN mkdir -p /app/storage/originals /app/storage/processed

# Default command runs API
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
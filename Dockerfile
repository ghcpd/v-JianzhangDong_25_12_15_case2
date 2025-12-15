FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    zip \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY input.py .
COPY input_backup.py .
COPY auto_test.py .
COPY run_test.sh .

# Make run_test.sh executable
RUN chmod +x run_test.sh

# Create necessary directories
RUN mkdir -p config logs

# Set environment variables
ENV FLASK_APP=input.py
ENV FLASK_ENV=production
ENV FLASK_DEBUG=False
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 5000

# Default command: run tests
CMD ["python", "auto_test.py"]

# Use an official lightweight Python image
FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY . ./

# Expose the Flask port (default 5000)
EXPOSE 5000

# Default command: run auto_test (can be overridden)
CMD ["python", "auto_test.py"]

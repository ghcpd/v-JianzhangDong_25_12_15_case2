FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . /app

# Expose Flask default port
EXPOSE 5000

# Example environment variables - supply real secrets via runtime environment
ENV FLASK_ENV=production
# PAYMENT_TOKEN, MAIL_SERVER_KEY, INTERNAL_AUTH, ADMIN_API_KEY must be provided at runtime

CMD ["python", "input.py"]

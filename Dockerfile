# Rafiq-AI - Backend Dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements
COPY requirements_api.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements_api.txt

# Copy application files
COPY app.py .
COPY frontend/ ./frontend/
COPY scripts/ ./scripts/
COPY .env .

# Expose port
EXPOSE 8000

# Run the application
CMD ["python", "app.py"]

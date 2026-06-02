FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (separate layer — Docker caches this if requirements.txt hasn't changed)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .


EXPOSE 8000

CMD ["gunicorn", "server:app", "--worker-class", "uvicorn.workers.UvicornWorker", "--workers", "2", "--bind", "0.0.0.0:8000", "--timeout", "300"]

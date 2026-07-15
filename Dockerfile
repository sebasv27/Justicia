FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["sh", "-c", "gunicorn --worker-class gthread --workers 1 --threads 100 --bind 0.0.0.0:${PORT:-5000} app:app"]

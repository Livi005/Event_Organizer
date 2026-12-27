FROM python:3.12-slim
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
COPY src/eventide ./src/eventide
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1
RUN useradd -m eventide && mkdir -p /app/logs && chown -R eventide:eventide /app
USER eventide
EXPOSE 8501
CMD ["sh","-c","exec waitress-serve --listen=0.0.0.0:${PORT:-8501} eventide.web.app:app"]

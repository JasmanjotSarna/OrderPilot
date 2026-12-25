FROM python:3.14-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m pilot && mkdir data && chown pilot data
COPY api api
COPY migrations migrations
COPY alembic.ini .
USER pilot
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

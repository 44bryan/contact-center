FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements.lock ./
# Constrain core versions while retaining the PostgreSQL binary and WebSocket extras.
RUN pip install --no-cache-dir -c requirements.lock -r requirements.txt
COPY . .
RUN useradd --create-home appuser && mkdir -p /app/data && chown -R appuser /app
USER appuser
EXPOSE 8000
# The update of the tables runs first. It keeps the data and does nothing when they are up to date.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]

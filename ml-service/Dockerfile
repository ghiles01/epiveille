FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1. Les dépendances d'abord : cette étape est gardée en cache
#    tant que requirements.txt ne change pas.
COPY requirements.txt ./
RUN pip install -r requirements.txt

# 2. Puis le code et les migrations.
COPY pyproject.toml ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
RUN pip install --no-deps -e .

RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

CMD ["uvicorn", "epiveille_ml.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

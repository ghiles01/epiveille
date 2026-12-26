FROM python:3.12-slim

# PIP_EXTRA_INDEX_URL : PyTorch en version CPU seulement (classifieur de veille, T18).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_EXTRA_INDEX_URL=https://download.pytorch.org/whl/cpu

WORKDIR /app

# 1. Les dépendances d'abord : cette étape est gardée en cache
#    tant que les fichiers requirements ne changent pas.
#    requirements-dev.txt : pytest et ruff, pour lancer les tests dans le conteneur.
# LightGBM a besoin de la bibliotheque OpenMP (libgomp), absente de l'image slim.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements.txt -r requirements-dev.txt

# 2. Puis le code et les migrations.
COPY pyproject.toml ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
RUN pip install --no-deps -e .

RUN useradd --create-home appuser \
    && install -d -o appuser -g appuser /data/storage /data/storage/datasets
USER appuser

EXPOSE 8000

CMD ["uvicorn", "epiveille_ml.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

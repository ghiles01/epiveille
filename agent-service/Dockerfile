FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 1. Les dépendances d'abord : cette étape est gardée en cache
#    tant que les fichiers requirements ne changent pas.
#    Les outils de test (pytest, ruff) sont inclus pour lancer les tests dans le conteneur.
COPY requirements.txt requirements-dev.txt ./
RUN pip install -r requirements.txt -r requirements-dev.txt

# 2. Puis le code.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-deps -e .

RUN useradd --create-home appuser
USER appuser

EXPOSE 8100

CMD ["uvicorn", "epiveille_agents.api.main:app", "--host", "0.0.0.0", "--port", "8100"]

"""Configuration du service, lue dans les variables d'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Chaque attribut correspond à une variable d'environnement du même nom."""

    model_config = SettingsConfigDict(extra="ignore")

    tz: str = "Europe/Paris"
    mlflow_tracking_uri: str = "http://mlflow:5000"
    prefect_api_url: str = "http://prefect:4200/api"
    backend_url: str = "http://backend:8080"
    sandbox_url: str = "http://sandbox:8001"


@lru_cache
def get_settings() -> Settings:
    """Renvoie la configuration, lue une seule fois."""
    return Settings()

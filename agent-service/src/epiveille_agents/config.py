"""Configuration du service, lue dans les variables d'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Chaque attribut correspond à une variable d'environnement du même nom."""

    model_config = SettingsConfigDict(extra="ignore")

    ml_service_url: str = "http://ml-service:8000"
    # Jeton partagé avec le backend : seul le backend peut appeler agent-service.
    internal_api_token: str = ""

    # Modèle de langage : "groq" (gratuit, clé sur console.groq.com).
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    # Nombre maximum d'allers-retours agent -> outil pour une question.
    max_steps: int = 8
    # Délai maximum d'un appel à ml-service, en secondes.
    http_timeout: float = 30.0


@lru_cache
def get_settings() -> Settings:
    """Renvoie la configuration, lue une seule fois."""
    return Settings()

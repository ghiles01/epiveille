"""Configuration du service, lue dans les variables d'environnement."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Chaque attribut correspond à une variable d'environnement du même nom."""

    model_config = SettingsConfigDict(extra="ignore")

    tz: str = "Europe/Paris"

    postgres_user: str = "epiveille"
    postgres_password: str = ""
    postgres_db: str = "epiveille"
    db_host: str = "db"
    db_port: int = 5432

    mlflow_tracking_uri: str = "http://mlflow:5000"
    prefect_api_url: str = "http://prefect:4200/api"
    backend_url: str = "http://backend:8080"
    sandbox_url: str = "http://sandbox:8001"
    internal_api_token: str = ""

    # Dossier des fichiers produits (jeux de données, modèles, rapports).
    storage_dir: str = "/data/storage"
    # Seuils partagés (alertes, dérive, recalcul) : voir config/settings.yaml.
    settings_file: str = "/config/settings.yaml"

    @property
    def database_url(self) -> URL:
        """Adresse de la base. URL.create gère les caractères spéciaux du mot de passe."""
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.db_host,
            port=self.db_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    """Renvoie la configuration, lue une seule fois."""
    return Settings()

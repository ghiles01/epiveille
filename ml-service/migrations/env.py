"""Configuration d'Alembic : applique les migrations du schéma ml, et seulement lui."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from epiveille_ml.core.config import get_settings

# Importer les modèles pour qu'Alembic les voie (db/models/__init__.py les liste tous).
from epiveille_ml.db import models  # noqa: F401
from epiveille_ml.db.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
SCHEMA = "ml"


def include_name(name, type_, parent_names):
    """Ne regarde que le schéma ml, jamais les tables du backend (schéma app)."""
    if type_ == "schema":
        return name == SCHEMA
    return True


def run_migrations_offline() -> None:
    """Génère le SQL sans se connecter à la base."""
    context.configure(
        url=get_settings().database_url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        version_table_schema=SCHEMA,
        include_schemas=True,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Se connecte à la base et applique les migrations."""
    engine = create_engine(get_settings().database_url)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=SCHEMA,
            include_schemas=True,
            include_name=include_name,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

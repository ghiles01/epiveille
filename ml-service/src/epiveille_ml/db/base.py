"""Classe mère de tous les modèles de la base (schéma ml)."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Toute table déclarée en héritant de cette classe va dans le schéma ml."""

    metadata = MetaData(schema="ml")

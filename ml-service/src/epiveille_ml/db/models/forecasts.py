"""Prévisions de la semaine, enregistrées par le cycle hebdomadaire. (T4)

Une ligne par modèle, semaine de départ, région, classe d'âge et horizon.
« week » est la dernière semaine connue au moment de la prévision ; « target_week » est la
semaine prévue (week + horizon). Relancer le cycle sur les mêmes données remplace les lignes
au lieu de les dupliquer (contrainte uq_forecast).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from epiveille_ml.db.base import Base


class Forecast(Base):
    __tablename__ = "forecasts"
    __table_args__ = (
        UniqueConstraint(
            "model_key", "week", "region_code", "age_group", "horizon", name="uq_forecast"
        ),
        Index("ix_forecasts_lookup", "region_code", "target_week"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    model_key: Mapped[str] = mapped_column(String(60))
    as_of: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    region_code: Mapped[str] = mapped_column(String(3))
    age_group: Mapped[str] = mapped_column(String(8))
    week: Mapped[str] = mapped_column(String(8))
    horizon: Mapped[int] = mapped_column(Integer)
    target_week: Mapped[str] = mapped_column(String(8))
    q10: Mapped[float] = mapped_column(Float)
    q50: Mapped[float] = mapped_column(Float)
    q90: Mapped[float] = mapped_column(Float)

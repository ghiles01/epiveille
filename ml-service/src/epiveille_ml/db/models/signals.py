"""Signaux de veille, collectés et classés chaque semaine. (T18)

Une ligne par signal (une adresse = un signal). Un même article revu les semaines suivantes
n'est pas réenregistré : « first_seen » garde la date de la première collecte. C'est cette date,
et non la date de publication, qui dit ce que la plateforme savait à une date donnée : pour
rejouer une saison, on ne lit que les signaux vus au plus tard à as_of.

« probability » et « relevant » sont la sortie du classifieur (veille/classifier.py) ;
« classifier » dit lequel a classé le signal (BiLSTM et son run MLflow, ou règle par mots-clés).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from epiveille_ml.db.base import Base


class Signal(Base):
    __tablename__ = "signals"
    __table_args__ = (Index("ix_signals_first_seen", "first_seen", "relevant"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(2000), unique=True)
    source: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(20))
    published_on: Mapped[date] = mapped_column(Date)
    first_seen: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text, default="")
    region_code: Mapped[str | None] = mapped_column(String(3), nullable=True)
    probability: Mapped[float] = mapped_column(Float)
    relevant: Mapped[bool] = mapped_column(Boolean)
    classifier: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

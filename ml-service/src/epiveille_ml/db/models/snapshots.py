"""Instantanés : chaque collecte d'une source, gardée telle quelle, jamais écrasée. (Lot 1)"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, LargeBinary, String, func
from sqlalchemy.orm import Mapped, mapped_column

from epiveille_ml.db.base import Base


class Snapshot(Base):
    """Une collecte : la source, la date « de la plateforme » et le fichier brut compressé.

    Le fichier brut permet de tout recalculer plus tard, même si la source change de format.
    sha256 (empreinte du fichier brut) évite d'enregistrer deux fois le même fichier.
    """

    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(40), index=True)
    as_of: Mapped[date] = mapped_column(Date)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    row_count: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    raw_gzip: Mapped[bytes] = mapped_column(LargeBinary)

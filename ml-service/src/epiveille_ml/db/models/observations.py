"""Observations : les valeurs au format commun, liées à leur instantané. (Lot 1)

Colonnes : docs/data_dictionary.md, section 2.
"""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from epiveille_ml.db.base import Base


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id", "region_code", "week", "indicator", "age_group", name="uq_observation"
        ),
        Index("ix_observations_lookup", "snapshot_id", "indicator", "region_code", "week"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("ml.snapshots.id", ondelete="CASCADE"))
    region_code: Mapped[str] = mapped_column(String(3))
    week: Mapped[str] = mapped_column(String(8))
    indicator: Mapped[str] = mapped_column(String(40))
    age_group: Mapped[str] = mapped_column(String(8))
    value: Mapped[float] = mapped_column(Float)

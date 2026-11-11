"""Stabilité des groupes d'un recalcul à l'autre. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    pass


def partition_stability(old_labels: Any, new_labels: Any) -> float:
    """Indice de Rand ajusté : 1 = partitions identiques."""
    raise NotImplementedYet("Stabilité des groupes", "lot 4")

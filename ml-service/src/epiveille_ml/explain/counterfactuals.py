"""Contrefactuels : les plus petits changements qui donneraient un autre résultat.
(Lot 2, codé en T7)

Même idée que DiCE en mode « random » : pour une ligne, on tire au hasard des versions
où 1 à MAX_CHANGES variables prennent des valeurs vues dans l'entraînement, on garde
celles qui changent la classe prédite, puis on choisit les plus proches (proximity) ou
les plus variées (diversity). Les valeurs proposées sont donc toujours réalistes.
Si rien ne change la classe, on recommence en autorisant jusqu'à MAX_CHANGES_WIDE variables.

Classification seulement. Les variables listées dans « immutable » (séparées par des
virgules : âge, sexe…) ne changent jamais.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.explain._common import plain

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd

MAX_ROWS = 5  # lignes expliquées par appel : la recherche est coûteuse
CANDIDATES = 2000
MAX_CHANGES = 3
MAX_CHANGES_WIDE = 10


class _Counterfactuals:
    def __init__(self, n_counterfactuals: int, immutable: str, preference: str) -> None:
        self.n = n_counterfactuals
        self.immutable = [name.strip() for name in immutable.split(",") if name.strip()]
        self.preference = preference

    def explain(
        self,
        model: Any,
        X: pd.DataFrame,
        y: pd.Series | None = None,
        background: pd.DataFrame | None = None,
        task: str = "classification",
    ) -> dict[str, Any]:
        if task != "classification":
            raise DataValidationError("Les contrefactuels sont disponibles en classification.")
        unknown = [name for name in self.immutable if name not in X.columns]
        if unknown:
            raise InvalidParamsError(
                f"Variables inconnues dans « immutable » : {', '.join(unknown)}"
            )
        mutable = [str(col) for col in X.columns if col not in self.immutable]
        if not mutable:
            raise InvalidParamsError("Toutes les variables sont figées : rien à changer.")
        pool = background if background is not None else X

        rows = [
            self._one_row(model, X.iloc[[position]], pool, mutable, position)
            for position in range(min(MAX_ROWS, len(X)))
        ]
        return {
            "method": "dice",
            "preference": self.preference,
            "immutable": self.immutable,
            "rows": rows,
            "note": None
            if all(row["counterfactuals"] for row in rows)
            else "Aucun scénario trouvé pour certaines lignes : moins de variables figées ?",
        }

    def _one_row(
        self,
        model: Any,
        original: pd.DataFrame,
        pool: pd.DataFrame,
        mutable: list[str],
        position: int,
    ) -> dict[str, Any]:
        found = self._search(model, original, pool, mutable, position, MAX_CHANGES)
        if not found["counterfactuals"] and len(mutable) > MAX_CHANGES:
            found = self._search(model, original, pool, mutable, position, MAX_CHANGES_WIDE)
        return found

    def _search(
        self,
        model: Any,
        original: pd.DataFrame,
        pool: pd.DataFrame,
        mutable: list[str],
        position: int,
        max_changes: int,
    ) -> dict[str, Any]:
        import numpy as np

        rng = np.random.default_rng(position)
        predicted = model.predict(original)[0]
        width = len(mutable)
        start = original[mutable].to_numpy()
        candidates = np.repeat(start, CANDIDATES, axis=0).astype(object)
        changed = np.zeros((CANDIDATES, width), dtype=bool)
        pool_values = pool[mutable].to_numpy()
        for k in range(CANDIDATES):
            count = rng.integers(1, min(max_changes, width) + 1)
            picked = rng.choice(width, size=count, replace=False)
            candidates[k, picked] = pool_values[rng.integers(len(pool_values)), picked]
            changed[k, picked] = True
        # Une valeur tirée peut être égale à l'originale : ce n'est pas un changement.
        changed &= candidates != start

        table = original.loc[original.index.repeat(CANDIDATES)].reset_index(drop=True)
        for j, column in enumerate(mutable):
            table[column] = candidates[:, j]
        table = table.astype(original.dtypes.to_dict())
        outcome = model.predict(table)

        scale = pool[mutable].std(ddof=0).replace(0, 1).fillna(1).to_numpy(dtype=float)
        distance = (np.abs(table[mutable].to_numpy(dtype=float) - start.astype(float)) / scale).sum(
            axis=1
        )
        flipped = np.flatnonzero((outcome != predicted) & changed.any(axis=1))
        order = sorted(flipped, key=lambda k: (int(changed[k].sum()), float(distance[k])))
        chosen = _choose(order, changed, self.n, self.preference)
        return {
            "position": position,
            "prediction": plain(predicted),
            "counterfactuals": [
                {
                    "prediction": plain(outcome[k]),
                    "distance": float(distance[k]),
                    "changes": [
                        {
                            "feature": mutable[j],
                            "from": plain(original.iloc[0][mutable[j]]),
                            "to": plain(table.iloc[k][mutable[j]]),
                        }
                        for j in np.flatnonzero(changed[k])
                    ],
                }
                for k in chosen
            ],
        }


def _choose(order: list[int], changed: np.ndarray, n: int, preference: str) -> list[int]:
    """proximity : les n plus proches. diversity : à chaque pas, celui qui touche les
    variables les moins utilisées par les scénarios déjà choisis."""
    seen: set[tuple[int, ...]] = set()
    unique = []
    for k in order:  # un seul scénario par ensemble de variables changées
        key = tuple(int(j) for j in changed[k].nonzero()[0])
        if key not in seen:
            seen.add(key)
            unique.append(k)
    if preference == "proximity":
        return unique[:n]
    chosen: list[int] = []
    used: set[int] = set()
    while unique and len(chosen) < n:
        best = min(unique, key=lambda k: len(set(changed[k].nonzero()[0]) & used))
        chosen.append(best)
        used |= set(changed[best].nonzero()[0])
        unique.remove(best)
    return chosen


@register(
    "explain",
    "dice",
    "Contrefactuels",
    description="Les plus petits changements qui donneraient un autre résultat.",
    params=(
        Param("n_counterfactuals", "int", 3, "Nombre de scénarios", min=1, max=10),
        Param("immutable", "str", "", "Variables qui ne peuvent pas changer"),
        Param(
            "preference", "choice", "proximity", "Préférence", choices=("proximity", "diversity")
        ),
    ),
    implemented=True,
)
def dice(**params: Any) -> Any:
    return _Counterfactuals(**params)

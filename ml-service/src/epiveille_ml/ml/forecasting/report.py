"""Tableau de comparaison des modèles sur une saison, à partir des données de la base. (T2)

Lancement :
    docker compose exec ml-service python -m epiveille_ml.ml.forecasting.report --season 2024-2025
"""

from __future__ import annotations

import argparse

from epiveille_ml.core import clock

MODELS = ("persistence", "seasonal_mean", "lightgbm_quantile")


def compare(observations, season: str, models=MODELS):
    """Un DataFrame : une ligne par modèle et horizon (MAE, couverture, largeur)."""
    import pandas as pd

    from epiveille_ml.ml.forecasting.backtest import backtest

    rows = []
    for key in models:
        result = backtest(key, observations, season)
        for horizon, metric in result["metrics"].items():
            rows.append({"modele": key, "horizon": horizon, **metric})
    return pd.DataFrame(rows)


def main() -> None:
    from epiveille_ml.db.repositories.observations import load_known_observations
    from epiveille_ml.db.session import SessionLocal

    parser = argparse.ArgumentParser(description="Compare les modèles de prévision.")
    parser.add_argument("--season", default="2024-2025", help="Saison testée, ex. 2024-2025")
    args = parser.parse_args()

    with SessionLocal() as session:
        observations = load_known_observations(session, clock.today())
    table = compare(observations, args.season)
    print(table.to_string(index=False, float_format=lambda value: f"{value:.3f}"))


if __name__ == "__main__":
    main()

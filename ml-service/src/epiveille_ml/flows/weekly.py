"""Le cycle hebdomadaire de la plateforme. (T4, puis lots 3 et 4)

Programmé chaque lundi à 6 h (heure de Paris), voir WEEKLY_CRON et flows/serve.py.
Lancement à la main : interface Prefect (http://localhost:4200, Deployments >
weekly-cycle > Run) ou :
    docker compose exec worker prefect deployment run "weekly-cycle/weekly-cycle"

Étapes :
    1. Collecter les nouvelles données (un instantané par source)        [T4, fait]
    2. Relire tout ce qui est connu à la date du jour                    [T4, fait]
    3. Contrôler les données, s'arrêter si elles sont inutilisables      [T4, contrôle simple]
    4. Prévoir avec le modèle en service et enregistrer les prévisions   [T4, fait]
    5. Prévenir le backend (alertes, bulletin)                           [T4, fait]
    6. Comparer les prévisions passées aux vraies valeurs, surveiller    [T10]
    7. Réentraîner si lifecycle/policy.py le demande                     [T11]
    8. Analyser : anomalies, saisons semblables, règles                  [lots 3-4]
    Veille : collecter, classer et enregistrer les signaux extérieurs,   [T18, fait]
       avant de prévenir le backend ; une panne n'arrête pas le cycle.

Les jeux de données (table de prévision, profils et courbes de saison, événements) ne sont
pas stockés : ils sont recalculés depuis les observations à chaque usage.

Toute la logique est dans run_cycle(), une fonction ordinaire : les tests l'appellent
sans Prefect, avec de fausses étapes.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date
from typing import TYPE_CHECKING, Any

from prefect import flow, get_run_logger

from epiveille_ml.core import clock
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.collect import SOURCES, collect
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.forecast_table import TARGET
from epiveille_ml.events import notify_backend
from epiveille_ml.ml.forecasting.production import CHAMPION, forecast_now
from epiveille_ml.veille.pipeline import run_veille

if TYPE_CHECKING:
    import pandas as pd

WEEKLY_CRON = "0 6 * * 1"  # chaque lundi à 6 h
EVENT = "forecasts_ready"
STALE_AFTER_WEEKS = 3  # au-delà, les données sont jugées en retard (signalé, pas bloquant)

module_log = logging.getLogger(__name__)


def load_known(as_of: date) -> pd.DataFrame:
    """Les observations de toutes les sources, telles que connues à as_of (vraie base)."""
    from epiveille_ml.db.repositories.observations import load_known_observations
    from epiveille_ml.db.session import SessionLocal

    with SessionLocal() as session:
        return load_known_observations(session, as_of)


def save(forecasts: pd.DataFrame, as_of: date, model_key: str) -> int:
    """Enregistre les prévisions dans la vraie base et valide."""
    from epiveille_ml.db.repositories.forecasts import save_forecasts
    from epiveille_ml.db.session import SessionLocal

    with SessionLocal() as session:
        count = save_forecasts(session, forecasts, as_of=as_of, model_key=model_key)
        session.commit()
        return count


def check(observations: pd.DataFrame, as_of: date) -> dict[str, Any]:
    """Contrôle simple avant de prévoir. Lève DataValidationError si c'est inutilisable.

    Le contrôle complet (data/validation.py, Pandera) viendra plus tard.
    """
    if observations.empty:
        raise DataValidationError(f"Aucune observation connue au {as_of}.")
    target = observations[observations["indicator"] == TARGET]
    if target.empty:
        raise DataValidationError(f"Indicateur à prévoir absent : {TARGET}.")
    last_week = str(target["week"].max())
    late = calendar.monday(calendar.week_of(as_of)) - calendar.monday(last_week)
    return {"lastWeek": last_week, "stale": late.days // 7 > STALE_AFTER_WEEKS}


def run_cycle(
    as_of: date | None = None,
    *,
    model_key: str = CHAMPION,
    model_params: dict[str, Any] | None = None,
    collect_source: Callable[..., Any] = collect,
    load_observations: Callable[[date], pd.DataFrame] = load_known,
    save_forecasts: Callable[[pd.DataFrame, date, str], int] = save,
    notify: Callable[[str, dict[str, Any]], bool] = notify_backend,
    veille: Callable[[date], dict[str, Any]] = run_veille,
    log: Any = module_log,
) -> dict[str, Any]:
    """Un tour du cycle. Renvoie le résumé envoyé au backend (clés en camelCase)."""
    as_of = as_of or clock.today()

    # 1. Collecte. Une source en panne n'arrête pas le cycle : on garde son dernier instantané.
    sources = []
    for source in SOURCES:
        try:
            result = collect_source(source, as_of=as_of)
        except Exception as error:  # site injoignable, format changé… on continue sans elle
            log.warning("%s : collecte impossible (%s), dernier instantané gardé.", source, error)
            sources.append({"source": source, "error": str(error)})
            continue
        log.info(
            "%s : instantané n°%s %s, jusqu'à %s",
            source,
            result.snapshot_id,
            "créé" if result.created else "inchangé",
            result.last_week,
        )
        sources.append(
            {
                "source": source,
                "snapshotId": result.snapshot_id,
                "created": result.created,
                "lastWeek": result.last_week,
            }
        )
    if all("error" in item for item in sources):
        raise DataValidationError("Aucune source n'a pu être collectée : cycle arrêté.")

    # 2 et 3. Ce qui est connu aujourd'hui, et contrôle.
    observations = load_observations(as_of)
    status = check(observations, as_of)
    if status["stale"]:
        log.warning("Dernière semaine connue %s : données en retard.", status["lastWeek"])

    # 4. Prévision et enregistrement.
    forecasts = forecast_now(observations, model_key, model_params)
    count = save_forecasts(forecasts, as_of, model_key)
    log.info("%s prévisions enregistrées (%s, depuis %s).", count, model_key, status["lastWeek"])

    # Veille (T18) : signaux extérieurs classés. Une panne n'empêche pas d'envoyer les prévisions.
    try:
        veille_summary = veille(as_of)
    except Exception as error:
        log.warning("Veille impossible (%s) : cycle poursuivi sans elle.", error)
        veille_summary = {"error": str(error) or type(error).__name__}

    # 5. Le backend décide ensuite des alertes et du bulletin.
    summary = {
        "asOf": as_of.isoformat(),
        "lastWeek": status["lastWeek"],
        "stale": status["stale"],
        "newData": any(item.get("created") for item in sources),
        "model": model_key,
        "forecasts": count,
        "regions": int(forecasts["region_code"].nunique()),
        "horizons": sorted(int(h) for h in forecasts["horizon"].unique()),
        "sources": sources,
        "veille": veille_summary,
    }
    summary["backendNotified"] = notify(EVENT, summary)
    return summary


@flow(name="weekly-cycle")
def weekly_cycle(as_of: date | None = None) -> dict[str, Any]:
    """Collecte, prévisions de la semaine, puis prévient le backend.

    as_of : date « de la plateforme », par défaut aujourd'hui (ou la date simulée du rejeu).
    """
    return run_cycle(as_of, log=get_run_logger())

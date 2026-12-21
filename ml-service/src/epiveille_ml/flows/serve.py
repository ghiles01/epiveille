"""Point d'entrée du worker : déclare les flows auprès de Prefect, puis attend les exécutions.

Pour ajouter un flow : l'importer ici et l'ajouter à la liste de serve().
Pour le programmer (chaque jeudi à 6 h, heure de Paris) :
    to_deployment(name=..., schedule=Cron("0 6 * * 4", timezone="Europe/Paris"))
Guide : docs/guides/12_ajouter_un_calcul_planifie.md
"""

from prefect import serve
from prefect.schedules import Cron

from epiveille_ml.flows.analysis_job import analysis_job
from epiveille_ml.flows.backfill import backfill
from epiveille_ml.flows.deployed_models import deployed_models
from epiveille_ml.flows.hello import hello
from epiveille_ml.flows.monthly_rules import monthly_rules
from epiveille_ml.flows.replay import replay
from epiveille_ml.flows.retrain import retrain
from epiveille_ml.flows.season_end import season_end
from epiveille_ml.flows.weekly import WEEKLY_CRON, weekly_cycle


def main() -> None:
    # Seul weekly-cycle est programmé ; les autres se lancent à la main pour l'instant.
    serve(
        hello.to_deployment(name="hello"),
        backfill.to_deployment(name="backfill"),
        weekly_cycle.to_deployment(
            name="weekly-cycle", schedule=Cron(WEEKLY_CRON, timezone="Europe/Paris")
        ),
        retrain.to_deployment(name="retrain"),
        monthly_rules.to_deployment(name="monthly-rules"),
        season_end.to_deployment(name="season-end"),
        analysis_job.to_deployment(name="analysis-job"),
        deployed_models.to_deployment(name="deployed-models"),
        replay.to_deployment(name="replay"),
    )


if __name__ == "__main__":
    main()

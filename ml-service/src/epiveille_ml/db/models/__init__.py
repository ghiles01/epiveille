"""Modèles SQLAlchemy du schéma ml : un fichier par domaine.

À créer :
- forecasts.py    : prévisions du cycle hebdomadaire                          [T4, fait]
- snapshots.py    : instantanés des données collectées (date, source, fichier)   [lot 1, fait]
- observations.py : valeurs hebdomadaires par région, indicateur, classe d'âge   [lot 1, fait]
- runs.py         : chaque entraînement ou analyse (type, paramètres, statut)   [lot 3]
- results.py      : prévisions, groupes, règles, anomalies, liés à un run       [lot 3-4]
- metrics.py      : historique de l'erreur, de la dérive et de la stabilité     [lot 3]
- signals.py      : signaux de veille classés pertinents ou non                  [T18, fait]

Chaque modèle hérite de epiveille_ml.db.base.Base (schéma ml automatique).
Ensuite : l'importer ici, puis créer la migration :
    docker compose exec ml-service alembic revision --autogenerate -m "description"
Guide : docs/guides/10_modifier_la_base.md
"""

from epiveille_ml.db.models.forecasts import Forecast
from epiveille_ml.db.models.observations import Observation
from epiveille_ml.db.models.signals import Signal
from epiveille_ml.db.models.snapshots import Snapshot

__all__ = ["Forecast", "Observation", "Signal", "Snapshot"]

"""Graphiques et corrélations d'une version enregistrée, via FastAPI."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.charts import CHART_KINDS
from epiveille_ml.storage import files

DATA = Path(__file__).parent / "data"
BASE = "/datasets/1/versions/1"
PASSAGES = "taux_passages_grippe_sau"
HOSPIT = "taux_hospit_grippe_sau"


@pytest.fixture(autouse=True)
def temporary_storage(tmp_path, monkeypatch):
    """Isole les données de chaque test du stockage de l'application."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)


@pytest.fixture
def odisse():
    """Conserve l'extrait en première version pour vérifier la version demandée."""
    files.save_dataset(read_table(str(DATA / "odisse_extrait.csv")), 1, 1)
    files.save_dataset(pd.DataFrame({"autre": [1]}), 1, 2)


@pytest.mark.parametrize("kind", CHART_KINDS)
def test_chart(client, kind):
    """Vérifie les six formes de réponse sur une semaine de Sentinelles."""
    raw = (DATA / "sentinelles_extrait.csv").read_bytes()
    df = sentinelles.parse(raw, as_of=date(2026, 12, 2))
    files.save_dataset(df[df["week"] == "2026-S47"], 1, 1)
    x, y = {
        "histogram": ("value", None),
        "boxplot": ("value", None),
        "bar": ("week", None),
        "scatter": ("region_code", "value"),
        "timeseries": ("week", "value"),
        "map": ("region_code", "value"),
    }[kind]
    params = {"kind": kind, "x": x}
    if y is not None:
        params["y"] = y
    response = client.get(f"{BASE}/charts", params=params)
    assert response.status_code == 200
    body = response.json()
    assert (body["kind"], body["x"], body["y"]) == (kind, x, y)
    data = body["data"]
    if kind == "histogram":
        assert sum(item["count"] for item in data) == 5
    elif kind == "boxplot":
        assert data["median"] == 120
        assert data["lowerWhisker"] == 109
        assert data["upperWhisker"] == 169
    elif kind == "bar":
        assert data == [{"label": "2026-S47", "count": 5, "percentage": 100}]
    elif kind == "scatter":
        assert {"x": 84, "y": 109} in data
    elif kind == "timeseries":
        assert {"x": "2026-S47", "y": 109} in data
    elif kind == "map":
        assert {"regionCode": "84", "value": 109} in data


def test_odisse_scatter(client, odisse):
    """Les douze couples complets proviennent bien de la première version."""
    params = {"kind": "scatter", "x": PASSAGES, "y": HOSPIT}
    response = client.get(f"{BASE}/charts", params=params)
    assert response.status_code == 200
    assert len(response.json()["data"]) == 12


@pytest.mark.parametrize(("method", "expected"), [("pearson", 0.951), ("spearman", 0.656)])
def test_matrix(client, odisse, method, expected):
    """Associe chaque coefficient au nombre de couples disponibles."""
    response = client.get(f"{BASE}/correlations", params={"method": method})
    assert response.status_code == 200
    body = response.json()
    assert body["method"] == method
    assert body["columns"][:2] == [PASSAGES, HOSPIT]
    assert body["matrix"][0][1] == expected
    assert body["counts"][0][1] == 12


def test_sentinelles_correlations(client):
    """Compare l'incidence et le taux avant normalisation des données Sentinelles."""
    df = pd.read_csv(
        DATA / "sentinelles_extrait.csv",
        encoding="iso-8859-1",
        comment="#",
        usecols=["inc", "inc100"],
    )
    files.save_dataset(df, 1, 1)
    matrix = client.get(f"{BASE}/correlations")
    target = client.get(f"{BASE}/correlations/target", params={"target": "inc100"})
    assert matrix.status_code == target.status_code == 200
    assert matrix.json()["matrix"][0][1] == 0.981
    assert target.json()["correlations"] == {"inc": 0.981}


def test_undefined_correlation(client):
    """La méthode par défaut est Pearson et un coefficient indéfini vaut null."""
    files.save_dataset(pd.DataFrame({"x": [1, 2], "y": [4, 4]}), 1, 1)
    response = client.get(f"{BASE}/correlations")
    assert response.status_code == 200
    assert response.json()["method"] == "pearson"
    assert response.json()["matrix"][0][1] is None


def test_target(client, odisse):
    """La cible est exclue des coefficients et les noms de colonnes restent intacts."""
    response = client.get(f"{BASE}/correlations/target", params={"target": HOSPIT})
    assert response.status_code == 200
    assert response.json() == {
        "target": HOSPIT,
        "method": "pearson",
        "correlations": {PASSAGES: 0.951, "taux_actes_grippe_sos": 0.821},
    }


@pytest.mark.parametrize(
    "path",
    [
        "charts?kind=inconnu&x=region",
        "charts?kind=bar&x=inconnue",
        "charts?kind=scatter&x=region",
        f"charts?kind=map&x=region&y={PASSAGES}",
        "correlations?method=inconnue",
        "correlations/target",
        "correlations/target?target=inconnue",
        "correlations/target?target=reglib",
    ],
)
def test_invalid_request(client, odisse, path):
    """Refuse les paramètres invalides et les régions dupliquées sur la carte."""
    response = client.get(f"{BASE}/{path}")
    assert response.status_code == 422
    assert response.json()["detail"]


@pytest.mark.parametrize(
    "path", ["charts?kind=bar&x=region", "correlations", "correlations/target?target=x"]
)
def test_missing_version(client, path):
    """Signale une version absente avant de tenter le calcul."""
    response = client.get(f"{BASE}/{path}")
    assert response.status_code == 404
    assert response.json()["detail"]

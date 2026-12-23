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


@pytest.mark.parametrize(
    "path",
    [
        "profile",
        f"charts?kind=histogram&x={PASSAGES}",
        "correlations?method=spearman",
        f"correlations/target?target={HOSPIT}",
    ],
)
def test_empty_filters_match_get(client, odisse, path):
    """Sans critère, les quatre réponses restent identiques aux lectures existantes."""
    url = f"{BASE}/{path}"
    original = client.get(url)
    response = client.post(url, json={"filters": []})
    assert original.status_code == response.status_code == 200
    assert response.json() == original.json()


def test_filtered_profile_and_map(client, odisse):
    """Les statistiques et la carte Odissé partagent la sélection, sans modifier la version."""
    selection = {
        "filters": [
            {"column": "semaine", "operator": "in", "values": ["2026-S47"]},
            {"column": "sursaud_cl_age_gene", "operator": "equals", "value": "Tous âges"},
        ]
    }
    response = client.post(f"{BASE}/profile", json=selection)
    assert response.status_code == 200
    body = response.json()
    assert body["profile"]["rowCount"] == 2
    assert body["profile"]["missingCount"] == 1
    assert body["statistics"][PASSAGES]["mean"] == 519.005
    assert any(w["type"] == "constant" and w["column"] == "semaine" for w in body["warnings"])

    params = {"kind": "map", "x": "region", "y": PASSAGES}
    chart = client.post(f"{BASE}/charts", params=params, json=selection)
    assert chart.status_code == 200
    assert chart.json()["data"] == [
        {"regionCode": "01", "value": 217.50951604},
        {"regionCode": "84", "value": 820.5},
    ]
    assert client.get(f"{BASE}/profile").json()["profile"]["rowCount"] == 13
    assert client.post(f"{BASE}/charts", params=params, json={"filters": []}).status_code == 422


def test_filtered_sentinelles(client):
    """Une borne seule et une recherche textuelle s'appliquent à la version demandée."""
    raw = (DATA / "sentinelles_extrait.csv").read_bytes()
    df = sentinelles.parse(raw, as_of=date(2026, 12, 2))
    files.save_dataset(df, 7, 2)
    response = client.post(
        "/datasets/7/versions/2/charts",
        params={"kind": "timeseries", "x": "week", "y": "value"},
        json={
            "filters": [
                {"column": "region_code", "operator": "between", "min": 84},
                {"column": "week", "operator": "contains", "value": "2026"},
            ]
        },
    )
    assert response.status_code == 200
    assert response.json()["data"] == [{"x": "2026-S01", "y": 650.0}, {"x": "2026-S47", "y": 109.0}]


@pytest.mark.parametrize("method", ["pearson", "spearman"])
def test_filtered_correlations(client, method):
    """Le dernier point inverse la tendance s'il est inclus par erreur."""
    df = pd.DataFrame({"x": [1, 2, 3, 4], "y": [3, 2, 1, 100], "actif": [True, True, True, False]})
    files.save_dataset(df, 1, 1)
    selection = {"filters": [{"column": "actif", "operator": "equals", "value": True}]}
    response = client.post(f"{BASE}/correlations", params={"method": method}, json=selection)
    assert response.status_code == 200
    assert response.json() == {
        "method": method,
        "columns": ["x", "y"],
        "matrix": [[1, -1], [-1, 1]],
        "counts": [[3, 3], [3, 3]],
    }
    target = client.post(f"{BASE}/correlations/target", params={"target": "y"}, json=selection)
    assert target.status_code == 200
    assert target.json() == {"target": "y", "method": "pearson", "correlations": {"x": -1}}


def test_empty_selection(client, odisse):
    """Une sélection sans ligne reste consultable et ne réaffiche jamais le jeu initial."""
    selection = {
        "filters": [{"column": "date_complet", "operator": "between", "max": "2000-01-01"}]
    }
    response = client.post(f"{BASE}/profile", json=selection)
    assert response.status_code == 200
    assert response.json()["profile"]["rowCount"] == 0
    assert response.json()["statistics"] == {}
    assert response.json()["warnings"] == []
    chart = client.post(f"{BASE}/charts?kind=histogram&x={PASSAGES}", json=selection)
    assert chart.status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"filters": None},
        {"filters": [], "extra": True},
        {"filters": [{"column": "region", "operator": "unknown"}]},
        {"filters": [{"column": "region", "operator": "contains", "value": False}]},
        {"filters": [{"column": "region", "operator": "in", "values": []}]},
        {"filters": [{"column": "region", "operator": "in", "values": [1]}]},
        {"filters": [{"column": "region", "operator": "equals", "value": "01", "min": 0}]},
        {"filters": [{"column": PASSAGES, "operator": "between", "min": None}]},
        {"filters": [{"column": PASSAGES, "operator": "between", "min": 10, "max": 0}]},
        {"filters": [{"column": PASSAGES, "operator": "between", "min": False}]},
        {"filters": [{"column": "absente", "operator": "equals", "value": "01"}]},
    ],
)
def test_invalid_filters(client, odisse, body):
    """Une erreur de format ou de sélection doit être signalée au client."""
    response = client.post(f"{BASE}/profile", json=body)
    assert response.status_code == 422
    assert response.json()["detail"]


def test_range_contract_excludes_explicit_null(client):
    """Le client peut omettre une borne, mais ne doit pas proposer null."""
    schema = client.app.openapi()["components"]["schemas"]["RangeFilter"]
    for key in ("min", "max"):
        assert key not in schema["required"]
        assert "null" not in {item["type"] for item in schema["properties"][key]["anyOf"]}


def test_filtered_missing_version(client):
    """Une version inexistante renvoie 404 même avec des filtres."""
    assert client.post(f"{BASE}/profile", json={"filters": []}).status_code == 404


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

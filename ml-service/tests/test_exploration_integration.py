"""Parcours local de la lecture des données à la sérialisation des résultats d'exploration."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import odisse, sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.data.type_detection import detect_types
from epiveille_ml.data.validation import validate
from epiveille_ml.exploration.charts import chart_data
from epiveille_ml.exploration.correlations import correlation_matrix, target_correlations
from epiveille_ml.exploration.profiling import profile_dataset
from epiveille_ml.exploration.statistics import describe_columns
from epiveille_ml.exploration.warnings import detect_warnings

DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize("extension", ["csv", "xlsx"])
def test_uploaded_file_exploration(tmp_path: Path, extension: str):
    """Les deux formats préservent les codes et donnent les mêmes mesures sur les lignes valides."""
    path = tmp_path / f"mesures.{extension}"
    table = pd.DataFrame(
        {
            "Code": ["001", "002", "003", "004", "005"],
            "Ville": ["Lyon", "Paris", "Lyon", "Paris", "Lyon"],
            "Age": [20, 30, 40, 50, 60],
            "Mesure": [2, None, 4, None, 6],
        }
    )
    if extension == "csv":
        table.to_csv(path, sep=";", encoding="utf-8-sig", index=False)
    else:
        table.to_excel(path, engine="openpyxl", index=False)

    df = validate(read_table(str(path)), "upload")
    original = df.copy()
    result = {
        "types": detect_types(df),
        "profile": profile_dataset(df),
        "statistics": describe_columns(df),
        "chart": chart_data(df, "scatter", "Age", "Mesure"),
        "correlations": correlation_matrix(df),
        "targetCorrelations": target_correlations(df, "Mesure"),
        "warnings": detect_warnings(df),
    }

    assert df["Code"].tolist() == table["Code"].tolist()
    assert result["types"]["Code"] == "text"
    assert result["profile"]["missingCount"] == 2
    assert result["statistics"]["Ville"]["mode"] == ["Lyon"]
    assert result["statistics"]["Mesure"]["mean"] == 4.0
    assert result["chart"]["data"] == [{"x": 20, "y": 2}, {"x": 40, "y": 4}, {"x": 60, "y": 6}]
    assert result["correlations"]["columns"] == ["Age", "Mesure"]
    assert result["correlations"]["counts"] == [[5, 3], [3, 3]]
    assert result["targetCorrelations"] == {"Age": 1.0}
    assert len(result["warnings"]) == 1
    warning = result["warnings"][0]
    assert warning["type"] == "highMissing"
    assert warning["column"] == "Mesure"
    assert warning["percentage"] == 40.0
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    pd.testing.assert_frame_equal(df, original)


@pytest.mark.parametrize(
    ("source", "connector", "indicator", "expected"),
    [
        ("sentinelles", sentinelles, "sentinelles_inc100", [762.0, 650.0, 109.0]),
        ("odisse", odisse, "urgences_taux", [640.0, 820.5]),
    ],
)
def test_collected_exploration(source, connector, indicator, expected):
    """Suit une série homogène pour éviter de mélanger régions, indicateurs ou classes d'âge."""
    raw = (DATA / f"{source}_extrait.csv").read_bytes()
    df = validate(connector.parse(raw, as_of=date(2026, 12, 2)), source)
    series = df[
        (df["region_code"] == "84") & (df["indicator"] == indicator) & (df["age_group"] == "tous")
    ]
    original = series.copy()
    result = {
        "types": detect_types(series),
        "profile": profile_dataset(series),
        "statistics": describe_columns(series),
        "chart": chart_data(series, "timeseries", "week", "value"),
        "warnings": detect_warnings(series),
    }

    assert result["types"]["value"] == "number"
    assert result["profile"]["rowCount"] == len(expected)
    assert result["profile"]["missingCount"] == 0
    assert result["statistics"]["value"]["mean"] == round(sum(expected) / len(expected), 3)
    assert [point["y"] for point in result["chart"]["data"]] == expected
    constants = {w["column"] for w in result["warnings"] if w["type"] == "constant"}
    assert constants == {"region_code", "indicator", "age_group"}
    with pytest.raises(DataValidationError, match="deux colonnes numériques"):
        correlation_matrix(series)
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    pd.testing.assert_frame_equal(series, original)

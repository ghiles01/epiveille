"""Tests de lecture des fichiers CSV et XLSX par read_table.

Chaque test utilise le dossier temporaire tmp_path fourni par pytest pour
contrôler le contenu et l'encodage du fichier indépendamment des autres tests.
"""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import read_table


def test_read_csv_comma(tmp_path: Path):
    """Vérifie la détection de la virgule, l'ordre des colonnes et les valeurs des âges."""
    path = tmp_path / "test.csv"
    path.write_text("Age,Sexe,Ville\n25,H,Lyon\n30,F,Paris", encoding="utf-8")

    df = read_table(str(path))

    assert df.shape == (2, 3)
    assert list(df.columns) == ["Age", "Sexe", "Ville"]
    assert df["Age"].tolist() == [25, 30]


def test_read_csv_semicolon(tmp_path: Path):
    """Vérifie que le point-virgule est détecté et que les accents UTF-8 sont conservés."""
    path = tmp_path / "test.csv"
    path.write_text("Age;Prénom\n25;André\n30;Léa", encoding="utf-8")

    df = read_table(str(path))

    assert list(df.columns) == ["Age", "Prénom"]
    assert df["Prénom"].tolist() == ["André", "Léa"]


def test_read_csv_cp1252(tmp_path: Path):
    """Vérifie que la lecture en CP1252 préserve les accents après l'échec du décodage UTF-8."""
    path = tmp_path / "test.csv"
    path.write_text("Age;Prénom\n25;André\n30;Léa", encoding="cp1252")

    df = read_table(str(path))

    assert df["Prénom"].tolist() == ["André", "Léa"]


def test_read_csv_custom_separator(tmp_path: Path):
    """Vérifie que le séparateur « | » fourni à read_table délimite bien deux colonnes."""
    path = tmp_path / "test.csv"
    path.write_text("Age|Ville\n25|Lyon\n30|Paris", encoding="utf-8")

    df = read_table(str(path), sep="|")

    assert df.shape == (2, 2)
    assert list(df.columns) == ["Age", "Ville"]


def test_read_csv_file_not_found(tmp_path: Path):
    """Vérifie que read_table lève FileNotFoundError si le fichier est absent."""
    path = tmp_path / "inexistant.csv"

    with pytest.raises(FileNotFoundError):
        read_table(str(path))


def test_read_csv_wrong_encoding(tmp_path: Path):
    """Vérifie qu'imposer UTF-8 désactive le repli sur CP1252 en cas d'erreur de décodage."""
    path = tmp_path / "test.csv"
    path.write_text("Age;Prénom\n25;André", encoding="cp1252")

    with pytest.raises(UnicodeDecodeError):
        read_table(str(path), encoding="utf-8")


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "utf-32"])
def test_read_csv_bom(tmp_path: Path, encoding: str):
    """Vérifie la détection automatique des encodages avec signature BOM."""
    path = tmp_path / "test.csv"
    path.write_text("Prénom;Age\nAndré;25\nLéa;30", encoding=encoding)

    df = read_table(str(path))

    assert df.shape == (2, 2)
    assert list(df.columns) == ["Prénom", "Age"]
    assert df["Prénom"].tolist() == ["André", "Léa"]
    assert df["Age"].tolist() == [25, 30]


def test_read_xlsx(tmp_path: Path):
    """Vérifie que la première feuille du classeur conserve les accents et les nombres."""
    path = tmp_path / "patients.xlsx"
    expected = pd.DataFrame({"Prénom": ["André", "Léa"], "Age": [25, 30]})
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        expected.to_excel(writer, sheet_name="Patients", index=False)
        pd.DataFrame({"Total": [2]}).to_excel(writer, sheet_name="Résumé", index=False)

    df = read_table(str(path))

    pd.testing.assert_frame_equal(df, expected)


def test_read_csv_preserves_codes(tmp_path: Path):
    """Vérifie qu'un zéro initial en fin de fichier préserve toute la colonne de codes."""
    path = tmp_path / "codes.csv"
    path.write_text("Code;Age;Vacciné\n11;0;True\n;25;False\n003;30;True", encoding="cp1252")

    df = read_table(str(path))

    assert df["Code"].dropna().tolist() == ["11", "003"]
    assert df["Code"].isna().sum() == 1
    assert df["Age"].tolist() == [0, 25, 30]
    assert pd.api.types.is_bool_dtype(df["Vacciné"])


def test_read_odisse_preserves_regions():
    """Conserve les codes régionaux de l'extrait Odissé et les taux numériques."""
    path = Path(__file__).parent / "data" / "odisse_extrait.csv"

    df = read_table(str(path))

    assert df["region"].unique().tolist() == ["01", "02", "03", "06", "11", "84", "94"]
    assert pd.api.types.is_numeric_dtype(df["taux_passages_grippe_sau"])


def test_read_csv_single_column(tmp_path: Path):
    """Ne confond pas une lettre de l'en-tête avec un séparateur."""
    path = tmp_path / "ages.csv"
    path.write_text("Age\n25\n30\n45\n50", encoding="utf-8")

    df = read_table(str(path))

    assert df.to_dict("list") == {"Age": [25, 30, 45, 50]}


def test_read_xlsx_preserves_leading_zeros(tmp_path: Path):
    """Préserve les codes Excel stockés en texte et le type numérique des âges."""
    path = tmp_path / "codes.xlsx"
    expected = pd.DataFrame({"Code": ["11", None, "001", "084"], "Age": [25, 30, 45, 50]})
    expected.to_excel(path, index=False, engine="openpyxl")

    df = read_table(str(path))

    assert df["Code"].dropna().tolist() == ["11", "001", "084"]
    assert df["Code"].isna().sum() == 1
    assert pd.api.types.is_integer_dtype(df["Age"])
    assert df["Age"].tolist() == [25, 30, 45, 50]


def test_read_csv_duplicate_headers(tmp_path: Path):
    """Refuse les en-têtes identiques avant le renommage automatique par pandas."""
    path = tmp_path / "doublons.csv"
    path.write_text('Age;"Age";Ville\n25;30;Lyon', encoding="utf-8")

    with pytest.raises(DataValidationError, match="colonnes dupliquées"):
        read_table(str(path))


def test_read_xlsx_duplicate_headers(tmp_path: Path):
    """Applique au premier onglet Excel la même règle que pour un CSV."""
    path = tmp_path / "doublons.xlsx"
    df = pd.DataFrame([[25, 30, "Lyon"]], columns=["Age", "Age", "Ville"])
    df.to_excel(path, index=False, engine="openpyxl")

    with pytest.raises(DataValidationError, match="colonnes dupliquées"):
        read_table(str(path))


def test_read_empty_csv(tmp_path: Path):
    """Signale un fichier sans en-tête ni observations."""
    path = tmp_path / "vide.csv"
    path.write_bytes(b"")

    with pytest.raises(DataValidationError, match="vide"):
        read_table(str(path))


def test_read_invalid_xlsx(tmp_path: Path):
    """Signale un classeur illisible avec une erreur de validation."""
    path = tmp_path / "invalide.xlsx"
    path.write_bytes(b"Faux classeur Excel")

    with pytest.raises(DataValidationError, match="Excel"):
        read_table(str(path))

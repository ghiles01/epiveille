"""Import de fichiers CSV et XLSX dans l'atelier."""

from pathlib import Path
from secrets import randbelow
from shutil import copyfileobj
from tempfile import TemporaryDirectory

from fastapi import APIRouter, UploadFile
from pandas.errors import ParserError

from epiveille_ml.api.schemas.datasets import DatasetSummaryOut
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import read_table
from epiveille_ml.data.validation import validate
from epiveille_ml.storage import files

router = APIRouter(prefix="/datasets", tags=["jeux de données"])


@router.post("", response_model=DatasetSummaryOut, status_code=201)
def upload(file: UploadFile) -> DatasetSummaryOut:
    """Valide le fichier et enregistre la première version du jeu de données."""
    name = (file.filename or "").replace("\\", "/").split("/")[-1].strip()
    extension = Path(name).suffix.lower()
    if extension not in {".csv", ".xlsx"}:
        raise DataValidationError("Sélectionnez un fichier CSV ou XLSX.")

    # Le nom fourni par le navigateur ne sert jamais de chemin sur le serveur.
    with TemporaryDirectory() as directory:
        path = Path(directory) / f"import{extension}"
        with path.open("wb") as stream:
            copyfileobj(file.file, stream)
        try:
            df = read_table(str(path))
        except (UnicodeError, ParserError) as error:
            raise DataValidationError("Le fichier CSV est illisible ou mal formé.") from error
        validate(df, "upload")

    # Réserver le dossier sans collision, avec un entier exact en JavaScript.
    while True:
        dataset_id = randbelow(2**53 - 1) + 1
        folder = files.dataset_path(dataset_id, 1).parent
        try:
            folder.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            continue
        break

    try:
        files.save_dataset(df, dataset_id, 1)
    except Exception:
        folder.rmdir()
        raise

    return DatasetSummaryOut(
        id=dataset_id,
        name=name,
        origin="UPLOADED",
        latest_version=1,
        description="Jeu de données importé.",
    )

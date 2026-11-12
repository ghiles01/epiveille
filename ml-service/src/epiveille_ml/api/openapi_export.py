"""Écrit le contrat de l'API de ml-service dans contracts/ml-service.openapi.json.

Le contrat décrit chaque route et chaque schéma JSON. Le backend (test MlServiceContractTest)
et l'interface (types générés) sont vérifiés par rapport à lui.

À relancer après toute modification d'une route ou d'un schéma dans api/ :
    docker compose exec ml-service python -m epiveille_ml.api.openapi_export

Option --check : n'écrit rien, échoue si le fichier n'est plus à jour.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# src/epiveille_ml/api/ -> racine du dépôt. Dans le conteneur, le dépôt est en "/" et
# le dossier contracts/ y est monté (voir docker-compose.yml).
CONTRACT_FILE = Path(__file__).resolve().parents[4] / "contracts" / "ml-service.openapi.json"


def render() -> str:
    """Le contrat, tel que le code actuel le produit (texte JSON stable)."""
    from epiveille_ml.api.main import app

    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


def is_up_to_date(path: Path = CONTRACT_FILE) -> bool:
    return path.is_file() and path.read_text(encoding="utf-8") == render()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="vérifier sans écrire")
    args = parser.parse_args(argv)

    if args.check:
        if is_up_to_date():
            print(f"Contrat à jour : {CONTRACT_FILE}")
            return 0
        print(
            f"Contrat périmé : {CONTRACT_FILE}\n"
            "Lancez : docker compose exec ml-service python -m epiveille_ml.api.openapi_export",
            file=sys.stderr,
        )
        return 1

    CONTRACT_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONTRACT_FILE.write_text(render(), encoding="utf-8", newline="\n")
    print(f"Contrat écrit : {CONTRACT_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

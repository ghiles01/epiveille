"""Le contrat contracts/ml-service.openapi.json doit décrire l'API telle qu'elle est codée.

Si ce test échoue après une modification de api/, régénérez le contrat :
    docker compose exec ml-service python -m epiveille_ml.api.openapi_export
puis ajoutez contracts/ml-service.openapi.json au commit.
"""

from epiveille_ml.api import openapi_export


def test_contract_file_is_up_to_date():
    path = openapi_export.CONTRACT_FILE
    assert path.is_file(), f"Contrat absent : {path}. Lancez openapi_export (voir ci-dessus)."
    assert openapi_export.is_up_to_date(), (
        "Le contrat ne correspond plus au code. Lancez : "
        "docker compose exec ml-service python -m epiveille_ml.api.openapi_export"
    )

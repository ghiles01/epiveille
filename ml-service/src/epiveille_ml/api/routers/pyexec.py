"""Exécution de code Python dans la sandbox. (Lot 5)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.pyexec.client import run_code

router = APIRouter(prefix="/pyexec", tags=["python"])


@router.post("")
def execute(body: dict[str, Any]) -> dict[str, Any]:
    """body : {"code": "...", "datasetId": 1, "version": 1}"""
    return run_code(body["code"], body["datasetId"], body["version"])

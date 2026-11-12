"""Transforme les erreurs de la plateforme en réponses HTTP.

Toutes les réponses d'erreur ont la même forme : {"detail": "message lisible"}.
Le backend relaie ce message à l'interface.
"""

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from epiveille_ml.core.errors import DataValidationError, NotFoundError, NotImplementedYet

# Morceaux de l'emplacement d'une erreur qui n'aident pas le lecteur.
_LOCATION_NOISE = {"body", "query", "path"}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotImplementedYet)
    async def not_implemented(request: Request, error: NotImplementedYet) -> JSONResponse:
        return JSONResponse(status_code=501, content={"detail": str(error)})

    @app.exception_handler(NotFoundError)
    async def not_found(request: Request, error: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(DataValidationError)
    async def invalid_data(request: Request, error: DataValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        """Requête mal formée : un message lisible, et le détail complet dans "errors"."""
        messages = []
        for item in error.errors():
            where = ".".join(str(part) for part in item["loc"] if part not in _LOCATION_NOISE)
            messages.append(f"{where} : {item['msg']}" if where else item["msg"])
        return JSONResponse(
            status_code=422,
            content={"detail": " ; ".join(messages), "errors": jsonable_encoder(error.errors())},
        )

"""Transforme les erreurs de la plateforme en réponses HTTP."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from epiveille_ml.core.errors import DataValidationError, NotImplementedYet


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotImplementedYet)
    async def not_implemented(request: Request, error: NotImplementedYet) -> JSONResponse:
        return JSONResponse(status_code=501, content={"detail": str(error)})

    @app.exception_handler(DataValidationError)
    async def invalid_data(request: Request, error: DataValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

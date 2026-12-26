"""Point d'entrée de l'API du service de calcul."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from epiveille_ml import __version__
from epiveille_ml.api.errors import install_error_handlers
from epiveille_ml.api.routers import (
    algorithms,
    analyses,
    datasets,
    explain,
    forecasts,
    jobs,
    models,
    preprocessing,
    profile,
    pyexec,
    signals,
    training,
)
from epiveille_ml.core import registry
from epiveille_ml.core.log import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    # Charge tous les algorithmes : une erreur dans l'un d'eux bloque le démarrage,
    # ce qui la rend visible tout de suite.
    registry.load_all()
    yield


app = FastAPI(
    title="EpiVeille ml-service",
    version=__version__,
    description="Service de calcul : données, modèles et analyses.",
    lifespan=lifespan,
)
install_error_handlers(app)

for module in (
    algorithms,
    datasets,
    profile,
    preprocessing,
    analyses,
    jobs,
    explain,
    forecasts,
    models,
    pyexec,
    signals,
    training,
):
    app.include_router(module.router)


@app.get("/health", tags=["santé"])
def health() -> dict[str, str]:
    """Indique que le service répond."""
    return {"status": "ok", "service": "ml-service", "version": __version__}

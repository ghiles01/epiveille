"""Point d'entrée de l'API du service de calcul."""

from fastapi import FastAPI

from epiveille_ml import __version__

app = FastAPI(
    title="EpiVeille ml-service",
    version=__version__,
    description="Service de calcul : données, modèles et analyses.",
)


@app.get("/health", tags=["santé"])
def health() -> dict[str, str]:
    """Indique que le service répond."""
    return {"status": "ok", "service": "ml-service", "version": __version__}

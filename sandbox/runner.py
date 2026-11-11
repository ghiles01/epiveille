"""Exécution isolée du code Python envoyé par ml-service.

Ce service n'a accès ni à Internet ni à la base de données.
L'exécution réelle du code sera implémentée par le lot 5.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="EpiVeille sandbox", version="0.1.0")


class RunRequest(BaseModel):
    """Code à exécuter et durée maximale autorisée."""

    code: str
    timeout_seconds: int = 10


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que le service répond."""
    return {"status": "ok", "service": "sandbox"}


@app.post("/run")
def run(request: RunRequest) -> dict:
    """Exécutera le code après validation par ast_guard (lot 5)."""
    raise HTTPException(status_code=501, detail="Exécution pas encore implémentée (lot 5).")

"""Choix du modèle de langage (LLM) utilisé par les agents. (T13)

À coder : build_llm(settings) renvoie le modèle choisi dans .env (LLM_PROVIDER),
par exemple ChatGroq (langchain-groq) avec GROQ_API_KEY et GROQ_MODEL.
"""

from epiveille_agents.config import Settings
from epiveille_agents.errors import NotImplementedYet


def build_llm(settings: Settings):
    """Crée le modèle de langage choisi dans .env."""
    raise NotImplementedYet("Choix du modèle de langage", "T13")

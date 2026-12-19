"""Choix du modèle de langage (LLM) utilisé par les agents. (T13)

Le modèle est choisi dans .env (LLM_PROVIDER). Par défaut : Groq, gratuit,
clé sur https://console.groq.com.
"""

from epiveille_agents.config import Settings
from epiveille_agents.errors import NotImplementedYet


def build_llm(settings: Settings):
    """Crée le modèle de langage choisi dans .env."""
    if settings.llm_provider == "groq":
        from langchain_groq import ChatGroq  # import ici : le service démarre plus vite

        # temperature=0 : des réponses stables d'une fois sur l'autre.
        return ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, temperature=0)
    raise NotImplementedYet(f"Modèle de langage « {settings.llm_provider} »", "T13")

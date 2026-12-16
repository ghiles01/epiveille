"""Outils des agents : chaque outil appelle une route de ml-service. (T13)

Règle : un agent ne calcule rien lui-même, il appelle les mêmes routes que l'atelier.
À coder : des fonctions décorées par @tool (langchain_core.tools), avec une docstring
claire (le LLM la lit pour choisir l'outil), renvoyées par build_tools().
"""

from epiveille_agents.errors import NotImplementedYet


def build_tools(ml_client):
    """Crée les outils, reliés au client HTTP vers ml-service."""
    raise NotImplementedYet("Outils des agents", "T13")

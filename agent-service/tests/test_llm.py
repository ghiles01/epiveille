"""Choix du modèle de langage (llm.py). Aucun appel au vrai LLM."""

import pytest

from epiveille_agents.config import Settings
from epiveille_agents.errors import NotImplementedYet
from epiveille_agents.llm import build_llm


def test_groq_par_defaut():
    llm = build_llm(Settings(groq_api_key="cle-de-test", groq_model="llama-3.3-70b-versatile"))
    assert type(llm).__name__ == "ChatGroq"
    assert llm.model_name == "llama-3.3-70b-versatile"


def test_fournisseur_inconnu_renvoie_pas_encore_code():
    with pytest.raises(NotImplementedYet):
        build_llm(Settings(llm_provider="inconnu"))

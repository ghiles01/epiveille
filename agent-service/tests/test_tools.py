"""Outils des agents (tools.py) : testés avec un faux ml-service, sans réseau."""

import httpx

from epiveille_agents.tools import build_tools


def outil(ml: httpx.Client, nom: str):
    """L'outil « nom » parmi ceux de build_tools."""
    return next(t for t in build_tools(ml) if t.name == nom)


def faux_ml_service(reponse):
    """Un client relié à un faux ml-service ; reponse(request) donne la réponse HTTP."""
    return httpx.Client(base_url="http://ml-service", transport=httpx.MockTransport(reponse))


def test_lister_algorithmes_transmet_la_famille():
    def reponse(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/algorithms"
        assert request.url.params["family"] == "classification"
        return httpx.Response(200, json=[{"key": "random_forest", "label": "Forêt aléatoire"}])

    resultat = outil(faux_ml_service(reponse), "lister_algorithmes").invoke(
        {"famille": "classification"}
    )

    assert resultat[0]["key"] == "random_forest"


def test_sans_famille_aucun_filtre_envoye():
    def reponse(request: httpx.Request) -> httpx.Response:
        assert "family" not in request.url.params
        return httpx.Response(200, json=[])

    assert outil(faux_ml_service(reponse), "lister_algorithmes").invoke({}) == []


def test_une_route_pas_encore_codee_devient_indisponible():
    def reponse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(501, json={"detail": "Persistance : pas encore implémenté (lot 3)."})

    resultat = outil(faux_ml_service(reponse), "lister_algorithmes").invoke({})

    assert resultat == {"indisponible": "Persistance : pas encore implémenté (lot 3)."}


def test_ml_service_injoignable_donne_un_message_clair():
    def reponse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refusé", request=request)

    resultat = outil(faux_ml_service(reponse), "lister_algorithmes").invoke({})

    assert resultat == {"erreur": "Le service de calcul ne répond pas."}

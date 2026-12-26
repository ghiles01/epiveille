"""Agent Veille : résume les signaux extérieurs de la semaine. (T18)

Les signaux sont collectés et classés (pertinent ou non) par ml-service chaque lundi ; l'agent
ne calcule rien : il les lit avec l'outil lister_signaux_veille et les résume pour un médecin.
Décider si un signal doit entrer dans le modèle de prévision revient à l'agent Juge (T19).

L'orchestrateur (T14) pourra brancher build_veille_graph comme un nœud de son graphe. En
attendant, la route POST /veille/resume d'agent-service l'appelle directement.
"""

from epiveille_agents.graph import build_graph

CONSIGNES_VEILLE = (
    "Tu es l'agent Veille d'EpiVeille, pour des médecins. Réponds en français, simplement. "
    "Ton travail : résumer les signaux extérieurs qui peuvent annoncer ou expliquer une "
    "évolution de la grippe (actualités de Santé publique France, presse, vagues de froid). "
    "Appelle toujours l'outil lister_signaux_veille avant de répondre. Regroupe les signaux "
    "par thème ou par région, cite pour chacun sa source et sa date, et mets en avant les plus "
    "probablement pertinents. N'invente jamais un signal ni un chiffre : tout vient de l'outil. "
    "S'il n'y a aucun signal pertinent, dis-le simplement. Si l'outil répond « indisponible » "
    "ou « erreur », dis-le honnêtement. Tu ne décides pas si un signal doit entrer dans le "
    "modèle de prévision : c'est le rôle de l'agent Juge."
)

# Les outils de l'agent Veille, parmi ceux de build_tools.
OUTILS = ("lister_signaux_veille",)


def build_veille_graph(llm, tools, checkpointer=None):
    """Le graphe de l'agent Veille : ses consignes et seulement ses outils."""
    own_tools = [t for t in tools if t.name in OUTILS]
    return build_graph(llm, own_tools, checkpointer, consignes=CONSIGNES_VEILLE)


def demande(region: str | None, jours: int) -> str:
    """La demande envoyée à l'agent pour un résumé de veille."""
    zone = f"la région de code {region} (et les signaux nationaux)" if region else "la France"
    return f"Résume les signaux de veille pertinents des {jours} derniers jours pour {zone}."

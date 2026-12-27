"""Vue hebdomadaire de l'emploi du temps : séances regroupées par jour, pour un enseignant, un groupe ou une salle."""
from __future__ import annotations

from app_responsable.services.tableau_de_bord_service import JOURS_DE_COURS

# vue -> (colonne de filtrage, libellé)
VUES = {"enseignant": ("enseignant_id", "Enseignant"), "groupe": ("liste_id", "Groupe"), "salle": ("salle_id", "Salle")}


def semaine(seances: list[dict], vue: str, cible_id: int) -> dict[str, list[dict]]:
    """{jour: séances triées par heure} pour la cible choisie ; tous les jours de cours sont présents."""
    if vue not in VUES:
        raise ValueError(f"Vue inconnue : {vue}")
    cle = VUES[vue][0]
    retenues = sorted((s for s in seances if s[cle] == cible_id), key=lambda s: (s["heure_debut"], s["heure_fin"]))
    par_jour: dict[str, list[dict]] = {jour: [] for jour in JOURS_DE_COURS}
    for s in retenues:
        par_jour.setdefault(s["jour"], []).append(s)
    return par_jour

"""Seuils de l'application (écran Paramètres) : bornes 1 à 120 minutes, règle salle vide >= seuil de retard."""
from __future__ import annotations

from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories.base import maintenant
from commun.repositories.parametres_repository import ParametresRepository

DEFAUTS = {"seuil_retard": 15, "delai_entree_enseignant": 15, "delai_enseignant_absent": 30,
           "delai_salle_vide": 20, "delai_sortie_non_badgee": 10}
LIBELLES = {
    "seuil_retard": "Seuil de retard (min)",
    "delai_entree_enseignant": "Entrée enseignant avant la séance (min)",
    "delai_enseignant_absent": "Délai avant alerte « enseignant absent » (min)",
    "delai_salle_vide": "Délai avant alerte « salle sans étudiant » (min)",
    "delai_sortie_non_badgee": "Délai avant « sortie non badgée » (min)",
}


class ParametresService:
    def __init__(self, repo: ParametresRepository | None = None):
        self._repo = repo or ParametresRepository()

    def lire(self) -> dict:
        ligne = self._repo.lire()
        if ligne is None:
            return {**DEFAUTS, "modifie_le": None, "modifie_par": None}
        return dict(ligne)

    def enregistrer(self, acteur: CompteResponsable, saisies: dict) -> str:
        valeurs: dict[str, int] = {}
        for cle in DEFAUTS:
            brut = str(saisies.get(cle, "")).strip()
            if not brut.isdigit() or not 1 <= int(brut) <= 120:
                raise ErreurMetier("Toutes les durées doivent être comprises entre 1 et 120 minutes.")
            valeurs[cle] = int(brut)
        if valeurs["delai_salle_vide"] < valeurs["seuil_retard"]:
            raise ErreurMetier(
                f"Règle métier violée : le délai de salle sans étudiant ({valeurs['delai_salle_vide']} min) "
                f"ne peut pas être inférieur au seuil de retard ({valeurs['seuil_retard']} min).")
        resume = ", ".join(f"{cle}={valeur}" for cle, valeur in valeurs.items())
        self._repo.enregistrer(acteur, valeurs, maintenant(), resume)
        return "Paramètres des seuils enregistrés."

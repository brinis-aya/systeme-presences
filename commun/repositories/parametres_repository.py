"""SQL des seuils du Responsable (table parametre_seuil, une seule ligne)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

CHAMPS = ("seuil_retard", "delai_entree_enseignant", "delai_enseignant_absent", "delai_salle_vide", "delai_sortie_non_badgee")


class ParametresRepository(Depot):
    def lire(self) -> sqlite3.Row | None:
        return self._un(f"SELECT {', '.join(CHAMPS)}, modifie_le, modifie_par FROM parametre_seuil WHERE id = 1")

    def enregistrer(self, acteur: CompteResponsable, valeurs: dict[str, int], horodatage: str, resume: str) -> None:
        with self._transaction() as cx:
            cx.execute(
                f"UPDATE parametre_seuil SET {', '.join(f'{c} = :{c}' for c in CHAMPS)}, modifie_le = :quand, modifie_par = :par WHERE id = 1",
                {**valeurs, "quand": horodatage, "par": acteur.libelle})
            tracer(cx, acteur, "modification", "paramètres seuils", resume, role="responsable")

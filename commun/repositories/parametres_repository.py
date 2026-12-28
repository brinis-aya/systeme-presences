"""SQL des seuils : table `seuil` du schéma commun, celle que lit le serveur local."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

# nom utilisé par l'écran -> colonne de la table seuil
COLONNES = {"seuil_retard": "retard", "delai_entree_enseignant": "delaientreeenseignant",
            "delai_enseignant_absent": "absenceenseignant", "delai_salle_vide": "sallesansetudiant",
            "delai_sortie_non_badgee": "sortienonbadgee"}


class ParametresRepository(Depot):
    def lire(self) -> sqlite3.Row | None:
        """Même ligne que celle retenue par le serveur local. None si aucun seuil n'est réglé."""
        alias = ", ".join(f"{colonne} AS {cle}" for cle, colonne in COLONNES.items())
        derniere = "FROM historiqueaction h {} WHERE h.detail LIKE '%seuil_retard=%' ORDER BY h.idaction DESC LIMIT 1"
        return self._un(
            f"""SELECT {alias},
                   (SELECT h.dateheure {derniere.format('')}) AS modifie_le,
                   (SELECT p.prenom || ' ' || p.nom {derniere.format('JOIN personne p ON p.idpersonne = h.idutilisateur')}) AS modifie_par
                FROM seuil WHERE idresponsable IN (SELECT r.idpersonne FROM responsabledepartement r
                    JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF')
                ORDER BY idresponsable LIMIT 1""")

    def enregistrer(self, acteur: CompteResponsable, valeurs: dict[str, int], horodatage: str, resume: str) -> None:
        colonnes = [COLONNES[c] for c in COLONNES]
        nombres = [valeurs[c] for c in COLONNES]
        with self._transaction() as cx:
            # les seuils sont ceux du département : toutes les lignes reçoivent les mêmes valeurs
            cx.execute(f"UPDATE seuil SET {', '.join(f'{c} = ?' for c in colonnes)}", nombres)
            cx.execute(f"INSERT OR IGNORE INTO seuil({', '.join(colonnes)}, idresponsable) VALUES (?, ?, ?, ?, ?, ?)",
                       (*nombres, acteur.id))
            tracer(cx, acteur, "modification", "paramètres seuils", resume)

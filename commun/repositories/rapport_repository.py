"""SQL de lecture pour les rapports : une ligne par étudiant et par rapport de présence (jointures faites ici)."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class RapportRepository(Depot):
    def presences(self) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT p.etudiant_id, p.statut, r.id AS rapport_id, r.date_saisie, r.matiere_id, m.nom AS matiere,
                      r.liste_id, l.nom AS groupe, l.niveau_id, l.specialite_id, s.enseignant_id, s.salle_id,
                      e.matricule, e.nom, e.prenom
               FROM presence p
               JOIN rapport r ON r.id = p.rapport_id
               JOIN matiere m ON m.id = r.matiere_id
               JOIN liste l ON l.id = r.liste_id
               JOIN etudiant e ON e.id = p.etudiant_id
               LEFT JOIN seance s ON s.id = r.seance_id
               ORDER BY r.date_saisie""")

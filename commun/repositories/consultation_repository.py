"""SQL de consultation du Responsable (lecture seule) : statistiques des étudiants, charge des enseignants, salles."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class ConsultationRepository(Depot):
    def etudiants(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT e.id, e.matricule, e.nom, e.prenom, e.niveau_id, e.specialite_id, n.nom AS niveau, sp.nom AS specialite,
                      (SELECT COUNT(*) FROM presence p WHERE p.etudiant_id = e.id AND p.statut = 'present') AS presents,
                      (SELECT COUNT(*) FROM presence p WHERE p.etudiant_id = e.id AND p.statut = 'absent') AS absents,
                      (SELECT GROUP_CONCAT(l.nom, ', ') FROM liste_etudiant le JOIN liste l ON l.id = le.liste_id
                        WHERE le.etudiant_id = e.id) AS groupes
               FROM etudiant_actif e JOIN niveau n ON n.id = e.niveau_id JOIN specialite sp ON sp.id = e.specialite_id
               WHERE (e.matricule || ' ' || e.nom || ' ' || e.prenom) LIKE ? ORDER BY e.nom, e.prenom""", (f"%{texte}%",))

    def historique_etudiant(self, etudiant_id: int) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT substr(r.date_saisie, 1, 10) AS date, m.nom AS matiere, p.statut
               FROM presence p JOIN rapport r ON r.id = p.rapport_id JOIN matiere m ON m.id = r.matiere_id
               WHERE p.etudiant_id = ? ORDER BY r.date_saisie DESC""", (etudiant_id,))

    def enseignants(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT e.id, e.nom, e.prenom, e.email, e.username,
                      (SELECT COUNT(*) FROM seance s WHERE s.enseignant_id = e.id) AS seances,
                      (SELECT GROUP_CONCAT(nom, ', ') FROM (SELECT DISTINCT m.nom AS nom FROM seance s
                         JOIN matiere m ON m.id = s.matiere_id WHERE s.enseignant_id = e.id ORDER BY m.nom)) AS matieres,
                      (SELECT COUNT(*) FROM notification n JOIN seance s ON s.id = n.seance_id
                        WHERE n.type = 'enseignant_absent' AND s.enseignant_id = e.id) AS absences
               FROM enseignant_actif e
               WHERE (e.nom || ' ' || e.prenom || ' ' || e.email) LIKE ? ORDER BY e.nom, e.prenom""", (f"%{texte}%",))

    def salles(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT sa.id, sa.nom, st.type, (SELECT COUNT(*) FROM seance s WHERE s.salle_id = sa.id) AS seances
               FROM salle sa LEFT JOIN salle_type st ON st.salle_id = sa.id
               WHERE sa.nom LIKE ? ORDER BY sa.nom""", (f"%{texte}%",))

"""SQL de consultation du Responsable (lecture seule) : étudiants, enseignants, salles.

Adapté au schéma commun (personne, utilisateur, presence, seance).
"""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class ConsultationRepository(Depot):
    def etudiants(self, texte: str = "") -> list[sqlite3.Row]:
        """Étudiants actifs. Les absences ne comptent que pour les séances terminées."""
        return self._lire(
            """SELECT e.idpersonne AS id, e.matricule, p.nom, p.prenom,
                      (SELECT GROUP_CONCAT(libelle, ', ') FROM (SELECT DISTINCT n.libelle FROM appartenance a
                         JOIN liste l USING(idliste) JOIN niveau n USING(idniveau)
                         WHERE a.idetudiant = e.idpersonne)) AS niveau,
                      (SELECT GROUP_CONCAT(libelle, ', ') FROM (SELECT DISTINCT sp.libelle FROM appartenance a
                         JOIN liste l USING(idliste) JOIN specialite sp USING(idspecialite)
                         WHERE a.idetudiant = e.idpersonne)) AS specialite,
                      (SELECT GROUP_CONCAT(l.nom, ', ') FROM appartenance a JOIN liste l USING(idliste)
                         WHERE a.idetudiant = e.idpersonne) AS groupes,
                      (SELECT COUNT(*) FROM presence pr JOIN seance s USING(idseance)
                         WHERE pr.idetudiant = e.idpersonne AND pr.statut <> 'ABSENT'
                           AND s.etat <> 'ENSEIGNANT_ABSENT') AS presents,
                      (SELECT COUNT(*) FROM presence pr JOIN seance s USING(idseance)
                         WHERE pr.idetudiant = e.idpersonne AND pr.statut = 'ABSENT'
                           AND s.etat = 'TERMINEE') AS absents
               FROM etudiant e JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne)
               WHERE u.statut = 'ACTIF' AND (e.matricule || ' ' || p.nom || ' ' || p.prenom) LIKE ?
               ORDER BY p.nom, p.prenom""", (f"%{texte}%",))

    def historique_etudiant(self, etudiant_id: int) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT s.date, m.nom AS matiere, pr.statut
               FROM presence pr JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere)
               WHERE pr.idetudiant = ? AND s.etat <> 'ENSEIGNANT_ABSENT'
                 AND (pr.statut <> 'ABSENT' OR s.etat = 'TERMINEE')
               ORDER BY s.date DESC, s.heuredebut DESC""", (etudiant_id,))

    def enseignants(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT p.idpersonne AS id, p.nom, p.prenom, p.email,
                      (SELECT COUNT(*) FROM seance s WHERE s.idenseignant = p.idpersonne) AS seances,
                      (SELECT GROUP_CONCAT(nom, ', ') FROM (SELECT DISTINCT m.nom FROM seance s
                         JOIN matiere m USING(idmatiere) WHERE s.idenseignant = p.idpersonne ORDER BY m.nom)) AS matieres,
                      (SELECT COUNT(*) FROM seance s
                         WHERE s.idenseignant = p.idpersonne AND s.etat = 'ENSEIGNANT_ABSENT') AS absences
               FROM enseignant e JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne)
               WHERE u.statut = 'ACTIF' AND (p.nom || ' ' || p.prenom || ' ' || COALESCE(p.email, '')) LIKE ?
               ORDER BY p.nom, p.prenom""", (f"%{texte}%",))

    def salles(self, texte: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT sa.idsalle AS id, sa.nom, sa.type,
                      (SELECT COUNT(*) FROM seance s WHERE s.idsalle = sa.idsalle) AS seances
               FROM salle sa WHERE sa.nom LIKE ? ORDER BY sa.nom""", (f"%{texte}%",))

    def horaires(self, debut: str, fin: str) -> list[sqlite3.Row]:
        """Séances datées entre deux jours inclus."""
        return self._lire(
            """SELECT idenseignant, idsalle, substr(heuredebut, 1, 5) AS heure_debut,
                      substr(heurefin, 1, 5) AS heure_fin
               FROM seance WHERE date BETWEEN ? AND ?""", (debut, fin))

"""SQL des rapports du Responsable (lecture seule), sur le schéma commun."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class RapportRepository(Depot):
    def presences(self, matiere: int | None, groupe: int | None, salle: int | None,
                  du: str, au: str) -> list[sqlite3.Row]:
        """Présences évaluées : hors « enseignant absent », et absences des seules séances terminées.

        Le groupe d'une ligne est le groupe de la séance auquel appartient l'étudiant.
        """
        return self._lire(
            """SELECT pr.idetudiant AS etudiant_id, e.matricule, p.nom || ' ' || p.prenom AS etudiant,
                      s.date, substr(s.heuredebut, 1, 5) AS heure, m.idmatiere AS matiere_id, m.nom AS matiere,
                      sa.nom AS salle, pr.statut,
                      s.idseance AS seance_id, s.idenseignant AS enseignant_id,
                      (SELECT group_concat(l.idniveau) FROM seanceliste sl JOIN liste l USING(idliste)
                         JOIN appartenance a ON a.idliste = sl.idliste AND a.idetudiant = pr.idetudiant
                        WHERE sl.idseance = s.idseance) AS niveaux,
                      (SELECT group_concat(l.nom, ', ') FROM seanceliste sl JOIN liste l USING(idliste)
                         JOIN appartenance a ON a.idliste = sl.idliste AND a.idetudiant = pr.idetudiant
                        WHERE sl.idseance = s.idseance) AS groupe
               FROM presence pr
               JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere) JOIN salle sa USING(idsalle)
               JOIN etudiant e ON e.idpersonne = pr.idetudiant
               JOIN utilisateur u ON u.idpersonne = e.idpersonne JOIN personne p ON p.idpersonne = e.idpersonne
               WHERE u.statut = 'ACTIF' AND s.etat <> 'ENSEIGNANT_ABSENT'
                 AND (pr.statut <> 'ABSENT' OR s.etat = 'TERMINEE')
                 AND (? IS NULL OR s.idmatiere = ?) AND (? IS NULL OR s.idsalle = ?)
                 AND (? IS NULL OR EXISTS (SELECT 1 FROM seanceliste sl JOIN appartenance a USING(idliste)
                        WHERE sl.idseance = s.idseance AND sl.idliste = ? AND a.idetudiant = pr.idetudiant))
                 AND (? = '' OR s.date >= ?) AND (? = '' OR s.date <= ?)
               ORDER BY s.date DESC, s.heuredebut DESC, etudiant""",
            (matiere, matiere, salle, salle, groupe, groupe, du, du, au, au))

    def salles(self) -> list[sqlite3.Row]:
        return self._lire("SELECT idsalle AS id, nom FROM salle ORDER BY nom")

    def horaires(self, du: str, au: str) -> list[sqlite3.Row]:
        return self._lire("SELECT idsalle, substr(heuredebut, 1, 5) AS debut, substr(heurefin, 1, 5) AS fin "
                          "FROM seance WHERE date BETWEEN ? AND ?", (du, au))

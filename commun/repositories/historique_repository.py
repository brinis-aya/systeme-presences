"""Historique des actions (EF-33) et des corrections (UC03) : écriture par ajout seulement (déclencheurs ES-07)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import GROUPES_DE_LA_SEANCE, Depot, maintenant


def tracer(cx: sqlite3.Connection, acteur: CompteResponsable, action: str, objet: str, detail: str = "") -> None:
    """À appeler DANS la transaction de l'action : l'action et sa trace sont validées ou annulées ensemble."""
    cx.execute("INSERT INTO historiqueaction(dateheure, action, detail, idutilisateur) VALUES (?, ?, ?, ?)",
               (maintenant(), f"{action} : {objet}", detail, acteur.id))


class HistoriqueRepository(Depot):
    def actions(self, *, date: str = "", texte: str = "", limite: int = 1000) -> list[sqlite3.Row]:
        return self._lire(
            """SELECT h.dateheure AS horodatage, u.login AS acteur, h.action, h.detail,
                      CASE WHEN a.idpersonne IS NOT NULL THEN 'Administrateur' WHEN r.idpersonne IS NOT NULL THEN 'Responsable'
                           WHEN e.idpersonne IS NOT NULL THEN 'Enseignant' ELSE 'Étudiant' END AS role
               FROM historiqueaction h JOIN utilisateur u ON u.idpersonne = h.idutilisateur
               LEFT JOIN administrateur a USING(idpersonne) LEFT JOIN responsabledepartement r USING(idpersonne) LEFT JOIN enseignant e USING(idpersonne)
               WHERE (? = '' OR substr(h.dateheure, 1, 10) = ?)
                 AND (? = '' OR u.login LIKE ? OR h.action LIKE ? OR h.detail LIKE ?)
               ORDER BY h.idaction DESC LIMIT ?""",
            (date, date, texte, *([f"%{texte}%"] * 3), limite))

    def corrections(self, *, enseignant_id: int | None = None, seance: str = "", date: str = "", limite: int = 1000) -> list[sqlite3.Row]:
        return self._lire(
            f"""SELECT * FROM (
                    SELECT c.idcorrection, c.dateheure AS horodatage, pe.prenom || ' ' || pe.nom AS auteur, c.idenseignant,
                           m.nom || ' ' || s.type || ' ' || COALESCE({GROUPES_DE_LA_SEANCE}, '') AS seance, s.date AS date_seance,
                           et.matricule || ' – ' || p.prenom || ' ' || p.nom AS etudiant,
                           c.ancienstatut AS ancien_statut, c.nouveaustatut AS nouveau_statut, c.motif
                    FROM correction c JOIN presence pr USING(idpresence) JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere)
                    JOIN etudiant et ON et.idpersonne = pr.idetudiant JOIN personne p ON p.idpersonne = pr.idetudiant
                    JOIN personne pe ON pe.idpersonne = c.idenseignant)
                WHERE (? IS NULL OR idenseignant = ?) AND (? = '' OR seance LIKE ?)
                  AND (? = '' OR substr(horodatage, 1, 10) = ? OR date_seance = ?)
                ORDER BY idcorrection DESC LIMIT ?""",
            (enseignant_id, enseignant_id, seance, f"%{seance}%", date, date, date, limite))

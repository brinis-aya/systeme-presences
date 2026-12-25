"""Lecture du journal des accès (UC29, table tentativeacces). Aucune écriture ici : le journal est alimenté par le serveur
local et protégé contre toute modification par des déclencheurs (ES-07)."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class JournalRepository(Depot):
    def salles(self) -> list[str]:
        return [r[0] for r in self._lire("SELECT nom FROM salle ORDER BY nom")]

    def lister(self, *, salle: str = "", du: str = "", au: str = "", personne: str = "", decision: str = "", limite: int = 2000) -> list[sqlite3.Row]:
        """Une personne sans compte (utilisateur) est un agent, même supprimé depuis."""
        motif = f"%{personne}%"
        return self._lire(
            """SELECT * FROM (
                   SELECT t.idacces, t.dateheure, substr(t.dateheure, 1, 10) AS date, substr(t.dateheure, 12, 8) AS heure, t.uid, t.decision, t.motif,
                          s.nom AS salle, pc.nom AS point, COALESCE(p.prenom || ' ' || p.nom, 'Carte inconnue') AS personne,
                          CASE WHEN p.idpersonne IS NULL THEN NULL WHEN et.idpersonne IS NOT NULL THEN 'etudiant'
                               WHEN en.idpersonne IS NOT NULL THEN 'enseignant' ELSE 'agent' END AS type_personne,
                          -- sens non stocké (EF-15) : premier badgeage autorisé de l'enseignant dans la séance = entrée
                          CASE WHEN en.idpersonne IS NULL OR t.decision <> 'AUTORISE' OR t.idseance IS NULL THEN ''
                               WHEN EXISTS (SELECT 1 FROM tentativeacces a JOIN badge ab ON ab.idbadge = a.idbadge
                                            WHERE ab.idpersonne = p.idpersonne AND a.idseance = t.idseance AND a.decision = 'AUTORISE'
                                              AND (a.dateheure < t.dateheure OR (a.dateheure = t.dateheure AND a.idacces < t.idacces)))
                               THEN 'Sortie' ELSE 'Entrée' END AS sens
                   FROM tentativeacces t JOIN salle s USING(idsalle) JOIN pointcontrole pc USING(idpoint)
                   LEFT JOIN badge b ON b.idbadge = t.idbadge LEFT JOIN personne p ON p.idpersonne = b.idpersonne
                   LEFT JOIN etudiant et ON et.idpersonne = p.idpersonne LEFT JOIN enseignant en ON en.idpersonne = p.idpersonne)
               WHERE (? = '' OR salle = ?) AND (? = '' OR date >= ?) AND (? = '' OR date <= ?)
                 AND (? = '' OR personne LIKE ? OR uid LIKE ?) AND (? = '' OR decision = ?)
               ORDER BY dateheure DESC, idacces DESC LIMIT ?""",
            (salle, salle, du, du, au, au, personne, motif, motif, decision, decision, limite))

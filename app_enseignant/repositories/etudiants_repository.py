"""Lecture des étudiants selon le schéma de référence."""

import sqlite3
from typing import Callable

from commun.database.connexion import connecter


class EtudiantsRepository:

    def __init__(
        self,
        fabrique_connexion: Callable[[], sqlite3.Connection] = connecter,
    ):
        self._connecter = fabrique_connexion

    def obtenir_etudiants(self, id_enseignant: int) -> list[dict]:
        cx = self._connecter()

        try:
            lignes = cx.execute(
                """
                SELECT DISTINCT
                    e.idpersonne AS id,
                    e.matricule,
                    p.nom,
                    p.prenom,
                    n.libelle AS niveau,
                    sp.libelle AS specialite,
                    l.nom AS groupe
                FROM seance s
                JOIN seanceliste sl
                    ON sl.idseance = s.idseance
                JOIN liste l
                    ON l.idliste = sl.idliste
                JOIN appartenance a
                    ON a.idliste = l.idliste
                JOIN etudiant e
                    ON e.idpersonne = a.idetudiant
                JOIN personne p
                    ON p.idpersonne = e.idpersonne
                JOIN utilisateur u
                    ON u.idpersonne = e.idpersonne AND u.statut = 'ACTIF'
                JOIN niveau n
                    ON n.idniveau = l.idniveau
                JOIN specialite sp
                    ON sp.idspecialite = l.idspecialite
                WHERE s.idenseignant = ?
                ORDER BY p.nom, p.prenom, l.nom
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()
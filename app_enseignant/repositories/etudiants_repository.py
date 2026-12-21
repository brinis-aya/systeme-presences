"""Requêtes SQL pour la consultation des étudiants."""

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
        """Retourne les étudiants des groupes de l'enseignant."""

        cx = self._connecter()

        try:
            lignes = cx.execute(
                """
                SELECT DISTINCT
                    e.id,
                    e.matricule,
                    e.nom,
                    e.prenom,
                    n.nom AS niveau,
                    sp.nom AS specialite,
                    l.nom AS groupe
                FROM seance s
                JOIN liste l ON l.id = s.liste_id
                JOIN liste_etudiant le ON le.liste_id = l.id
                JOIN etudiant e ON e.id = le.etudiant_id
                JOIN niveau n ON n.id = e.niveau_id
                JOIN specialite sp ON sp.id = e.specialite_id
                WHERE s.enseignant_id = ?
                ORDER BY e.nom, e.prenom
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()
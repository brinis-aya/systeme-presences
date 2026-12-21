"""Requêtes SQL de lecture de l'emploi du temps Enseignant."""

from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter


class EmploiDuTempsRepository:
    def __init__(
        self,
        fabrique_connexion: Callable[[], sqlite3.Connection] = connecter,
    ):
        self._connecter = fabrique_connexion

    def obtenir_seances(self, id_enseignant: int) -> list[dict]:
        """Retourne les séances de l'enseignant connecté."""

        cx = self._connecter()

        try:
            lignes = cx.execute(
                """
                SELECT
                    s.id,
                    s.jour,
                    s.heure_debut,
                    s.heure_fin,
                    m.nom AS matiere,
                    sa.nom AS salle,
                    ts.valeur AS type_seance,
                    l.nom AS groupe

                FROM seance s

                JOIN matiere m ON m.id = s.matiere_id
                JOIN salle sa ON sa.id = s.salle_id
                JOIN type_seance ts ON ts.id = s.type_id
                JOIN liste l ON l.id = s.liste_id

                WHERE s.enseignant_id = ?

                ORDER BY
                    CASE s.jour
                        WHEN 'Dimanche' THEN 1
                        WHEN 'Lundi' THEN 2
                        WHEN 'Mardi' THEN 3
                        WHEN 'Mercredi' THEN 4
                        WHEN 'Jeudi' THEN 5
                        WHEN 'Vendredi' THEN 6
                        WHEN 'Samedi' THEN 7
                        ELSE 8
                    END,
                    s.heure_debut
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()
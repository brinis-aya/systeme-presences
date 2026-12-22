"""Lecture de l'emploi du temps selon le schéma de référence."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Callable

from commun.database.connexion import connecter


JOURS = (
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Vendredi",
    "Samedi",
    "Dimanche",
)


class EmploiDuTempsRepository:
    def __init__(
        self,
        fabrique_connexion: Callable[[], sqlite3.Connection] = connecter,
    ):
        self._connecter = fabrique_connexion

    def obtenir_seances(self, id_enseignant: int) -> list[dict]:
        """Retourne les séances datées de l'enseignant."""

        cx = self._connecter()

        try:
            lignes = cx.execute(
                """
                SELECT
                    s.idseance AS id,
                    s.date,
                    s.heuredebut AS heure_debut,
                    s.heurefin AS heure_fin,
                    m.nom AS matiere,
                    sa.nom AS salle,
                    s.type AS type_seance,
                    (
                        SELECT group_concat(g.nom, ', ')
                        FROM (
                            SELECT l.nom
                            FROM seanceliste sl
                            JOIN liste l ON l.idliste = sl.idliste
                            WHERE sl.idseance = s.idseance
                            ORDER BY l.nom
                        ) AS g
                    ) AS groupe
                FROM seance s
                JOIN matiere m ON m.idmatiere = s.idmatiere
                JOIN salle sa ON sa.idsalle = s.idsalle
                WHERE s.idenseignant = ?
                ORDER BY s.date, s.heuredebut, s.idseance
                """,
                (id_enseignant,),
            ).fetchall()

            resultat = []

            for ligne in lignes:
                seance = dict(ligne)
                jour = date.fromisoformat(seance.pop("date"))
                seance["jour"] = JOURS[jour.weekday()]
                seance["groupe"] = seance["groupe"] or "Aucun groupe"
                seance["heure_debut"] = seance["heure_debut"][:5]
                seance["heure_fin"] = seance["heure_fin"][:5]
                resultat.append(seance)

            return resultat

        finally:
            cx.close()
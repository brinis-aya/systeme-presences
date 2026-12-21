"""Requêtes SQL pour la saisie des présences."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Callable

from commun.database.connexion import connecter


class SaisiePresenceRepository:

    def __init__(
        self,
        fabrique_connexion: Callable[[], sqlite3.Connection] = connecter,
    ):
        self._connecter = fabrique_connexion

    def obtenir_seances(self, id_enseignant: int) -> list[dict]:
        """Retourne les séances de l'enseignant."""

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
                    l.nom AS groupe,
                    s.liste_id,
                    s.matiere_id
                FROM seance s
                JOIN matiere m ON m.id = s.matiere_id
                JOIN salle sa ON sa.id = s.salle_id
                JOIN type_seance ts ON ts.id = s.type_id
                JOIN liste l ON l.id = s.liste_id
                WHERE s.enseignant_id = ?
                ORDER BY s.jour, s.heure_debut
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def obtenir_etudiants(self, id_seance: int) -> list[dict]:
        """Retourne les étudiants du groupe associé à une séance."""

        cx = self._connecter()

        try:
            lignes = cx.execute(
                """
                SELECT
                    e.id,
                    e.matricule,
                    e.nom,
                    e.prenom
                FROM seance s
                JOIN liste_etudiant le ON le.liste_id = s.liste_id
                JOIN etudiant e ON e.id = le.etudiant_id
                WHERE s.id = ?
                ORDER BY e.nom, e.prenom
                """,
                (id_seance,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def enregistrer_presences(
        self,
        id_seance: int,
        presences: list[dict],
    ) -> int:
        """Enregistre ou actualise les présences d'une séance pour aujourd'hui."""

        if not presences:
            raise ValueError("La liste des présences est vide.")

        for presence in presences:
            if presence["statut"] not in ("present", "absent"):
                raise ValueError("Statut de présence invalide.")

        cx = self._connecter()

        try:
            with cx:
                seance = cx.execute(
                    """
                    SELECT matiere_id, liste_id
                    FROM seance
                    WHERE id = ?
                    """,
                    (id_seance,),
                ).fetchone()

                if seance is None:
                    raise ValueError("Séance introuvable.")

                # Vérifier que tous les étudiants appartiennent au groupe.
                etudiants_autorises = {
                    ligne["id"]
                    for ligne in cx.execute(
                        """
                        SELECT etudiant_id AS id
                        FROM liste_etudiant
                        WHERE liste_id = ?
                        """,
                        (seance["liste_id"],),
                    ).fetchall()
                }

                for presence in presences:
                    if presence["etudiant_id"] not in etudiants_autorises:
                        raise ValueError("Étudiant non associé à cette séance.")

                maintenant = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                date_jour = maintenant[:10]

                rapport = cx.execute(
                    """
                    SELECT id
                    FROM rapport
                    WHERE seance_id = ?
                      AND date(date_saisie) = ?
                    """,
                    (id_seance, date_jour),
                ).fetchone()

                if rapport:
                    id_rapport = rapport["id"]
                else:
                    curseur = cx.execute(
                        """
                        INSERT INTO rapport (
                            nom,
                            date_saisie,
                            statut,
                            seance_id,
                            matiere_id,
                            liste_id
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            f"Rapport du {date_jour}",
                            maintenant,
                            "SAISI_SEMAINE",
                            id_seance,
                            seance["matiere_id"],
                            seance["liste_id"],
                        ),
                    )

                    id_rapport = curseur.lastrowid

                for presence in presences:
                    cx.execute(
                        """
                        INSERT INTO presence (
                            rapport_id,
                            etudiant_id,
                            statut
                        )
                        VALUES (?, ?, ?)
                        ON CONFLICT(rapport_id, etudiant_id)
                        DO UPDATE SET statut = excluded.statut
                        """,
                        (
                            id_rapport,
                            presence["etudiant_id"],
                            presence["statut"],
                        ),
                    )

                return id_rapport

        finally:
            cx.close()
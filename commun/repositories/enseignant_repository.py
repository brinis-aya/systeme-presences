"""Accès SQL à la table enseignant."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter


class EnseignantRepository:
    def __init__(self, fabrique_connexion: Callable[[], sqlite3.Connection] = connecter):
        self._connecter = fabrique_connexion

    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        """Recherche un enseignant par son identifiant."""
        cx = self._connecter()
        try:
            return cx.execute(
                """
                SELECT id, username, mot_de_passe, nom, prenom, email
                FROM enseignant
                WHERE username = ?
                """,
                (username,),
            ).fetchone()
        finally:
            cx.close()

    def mettre_a_jour_mot_de_passe(self, id_enseignant: int, mot_de_passe_hache: str) -> None:
        """Met à jour le hachage du mot de passe."""
        cx = self._connecter()
        try:
            with cx:
                cx.execute(
                    "UPDATE enseignant SET mot_de_passe = ? WHERE id = ?",
                    (mot_de_passe_hache, id_enseignant),
                )
        finally:
            cx.close()
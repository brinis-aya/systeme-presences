"""Accès SQL à la table `responsable` (seul endroit où ce SQL est écrit)."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter


class ResponsableRepository:
    def __init__(self, fabrique_connexion: Callable[[], sqlite3.Connection] = connecter):
        self._connecter = fabrique_connexion

    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        """Recherche exacte, sensible à la casse (comme `username = ?` dans OrientDB)."""
        cx = self._connecter()
        try:
            return cx.execute(
                "SELECT id, username, mot_de_passe, nom, prenom, email FROM responsable WHERE username = ?",
                (username,),
            ).fetchone()
        finally:
            cx.close()

    def creer_si_aucun(self, username: str, mot_de_passe_hache: str) -> bool:
        """Crée le premier compte Responsable si la table est vide. Retourne True s'il a été créé."""
        cx = self._connecter()
        try:
            with cx:
                cur = cx.execute(
                    "INSERT INTO responsable(username, mot_de_passe) "
                    "SELECT ?, ? WHERE NOT EXISTS (SELECT 1 FROM responsable)",
                    (username, mot_de_passe_hache),
                )
                return cur.rowcount == 1
        finally:
            cx.close()

    def mettre_a_jour_mot_de_passe(self, id_responsable: int, mot_de_passe_hache: str) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("UPDATE responsable SET mot_de_passe = ? WHERE id = ?", (mot_de_passe_hache, id_responsable))
        finally:
            cx.close()

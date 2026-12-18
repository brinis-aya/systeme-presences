"""Accès SQL à la table `administrateur` (connexion et blocage ES-04)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteAdministrateur
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer


class AdministrateurRepository(Depot):
    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        return self._un("SELECT id, username, mot_de_passe, nom, prenom, email, echecs_connexion, bloque_jusqu_a "
                        "FROM administrateur WHERE username = ?", (username,))

    def creer(self, username: str, mot_de_passe_hache: str) -> int:
        with self._transaction() as cx:
            return cx.execute("INSERT INTO administrateur(username, mot_de_passe) VALUES (?, ?)", (username, mot_de_passe_hache)).lastrowid

    def enregistrer_echec(self, id_admin: int, echecs: int, bloque_jusqu_a: str | None) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE administrateur SET echecs_connexion = ?, bloque_jusqu_a = ? WHERE id = ?", (echecs, bloque_jusqu_a, id_admin))
            if bloque_jusqu_a:
                compte = cx.execute("SELECT id, username FROM administrateur WHERE id = ?", (id_admin,)).fetchone()
                tracer(cx, CompteAdministrateur(compte["id"], compte["username"]), "blocage", "compte",
                       f"5 tentatives échouées : bloqué jusqu'à {bloque_jusqu_a}")

    def enregistrer_succes(self, compte: CompteAdministrateur, mot_de_passe_hache: str | None = None) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE administrateur SET echecs_connexion = 0, bloque_jusqu_a = NULL, "
                       "mot_de_passe = COALESCE(?, mot_de_passe) WHERE id = ?", (mot_de_passe_hache, compte.id))
            tracer(cx, compte, "connexion", "session")

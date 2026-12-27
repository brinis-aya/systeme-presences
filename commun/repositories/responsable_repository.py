"""Accès SQL à la table `responsable` (seul endroit où ce SQL est écrit)."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter
from commun.models.compte import CompteResponsable
from commun.repositories.historique_repository import tracer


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

    def trouver_par_id(self, id_responsable: int) -> sqlite3.Row | None:
        cx = self._connecter()
        try:
            return cx.execute("SELECT id, username, mot_de_passe, nom, prenom, email FROM responsable WHERE id = ?",
                              (id_responsable,)).fetchone()
        finally:
            cx.close()

    def modifier_profil(self, acteur: CompteResponsable, nom: str, prenom: str, email: str) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("UPDATE responsable SET nom = ?, prenom = ?, email = ? WHERE id = ?", (nom, prenom, email, acteur.id))
                tracer(cx, acteur, "modification", "profil", "Mise à jour des informations du profil", role="responsable")
        finally:
            cx.close()

    def changer_mot_de_passe(self, acteur: CompteResponsable, mot_de_passe_hache: str) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("UPDATE responsable SET mot_de_passe = ? WHERE id = ?", (mot_de_passe_hache, acteur.id))
                tracer(cx, acteur, "sécurité", "mot de passe", "Changement du mot de passe", role="responsable")
        finally:
            cx.close()

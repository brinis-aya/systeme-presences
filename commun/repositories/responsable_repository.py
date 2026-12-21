"""Accès SQL aux comptes Responsable du département (connexion)."""
from __future__ import annotations

import sqlite3

from commun.repositories.compte_repository import CompteRepository, creer_utilisateur


class ResponsableRepository(CompteRepository):
    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        """Recherche exacte, sensible à la casse (comme `username = ?` dans OrientDB)."""
        return self.trouver("responsable", username)

    def creer_si_aucun(self, username: str, mot_de_passe_hache: str) -> bool:
        """Crée le premier compte Responsable s'il n'y en a aucun. Retourne True s'il a été créé."""
        with self._transaction() as cx:
            if cx.execute("SELECT 1 FROM responsabledepartement").fetchone():
                return False
            cx.execute("INSERT INTO responsabledepartement VALUES (?)", (creer_utilisateur(cx, username, mot_de_passe_hache, username, ""),))
            return True

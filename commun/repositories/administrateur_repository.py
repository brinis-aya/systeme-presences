"""Accès SQL aux comptes administrateur (connexion et blocage ES-04)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteAdministrateur
from commun.repositories.compte_repository import CompteRepository, creer_utilisateur
from commun.repositories.historique_repository import tracer


class AdministrateurRepository(CompteRepository):
    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        return self.trouver("administrateur", username)

    def creer(self, username: str, mot_de_passe_hache: str, nom: str, prenom: str, email: str) -> int:
        with self._transaction() as cx:
            id_ = creer_utilisateur(cx, username, mot_de_passe_hache, nom, prenom, email)
            cx.execute("INSERT INTO administrateur VALUES (?)", (id_,))
            return id_

    def enregistrer_echec(self, compte: CompteAdministrateur, echecs: int, date_blocage: str | None) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET tentativesechouees = ?, dateblocage = ? WHERE idpersonne = ?", (echecs, date_blocage, compte.id))
            if date_blocage:
                tracer(cx, compte, "blocage", "compte", f"5 tentatives échouées : bloqué 15 minutes à partir de {date_blocage}")

    def enregistrer_succes(self, compte: CompteAdministrateur, mot_de_passe_hache: str | None = None) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET tentativesechouees = 0, dateblocage = NULL, "
                       "motdepassehash = COALESCE(?, motdepassehash) WHERE idpersonne = ?", (mot_de_passe_hache, compte.id))
            tracer(cx, compte, "connexion", "session")

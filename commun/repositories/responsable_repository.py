"""Accès SQL aux comptes Responsable du département (connexion)."""
from __future__ import annotations

import sqlite3

from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories.compte_repository import CompteRepository, creer_utilisateur
from commun.repositories.historique_repository import tracer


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

    # ---------- profil (écran « Mon profil ») ----------------------------------------------------------
    def trouver_par_id(self, id_responsable: int) -> sqlite3.Row | None:
        with self._transaction() as cx:
            return cx.execute(
                """SELECT p.idpersonne AS id, u.login AS username, u.motdepassehash AS mot_de_passe,
                          p.nom, p.prenom, p.email
                   FROM responsabledepartement r JOIN utilisateur u USING(idpersonne) JOIN personne p USING(idpersonne)
                   WHERE r.idpersonne = ?""", (id_responsable,)).fetchone()

    def modifier_profil(self, acteur: CompteResponsable, nom: str, prenom: str, email: str) -> None:
        try:
            with self._transaction() as cx:
                cx.execute("UPDATE personne SET nom = ?, prenom = ?, email = ? WHERE idpersonne = ?",
                           (nom, prenom, email or None, acteur.id))
                tracer(cx, acteur, "modification", "profil", "Mise à jour des informations du profil")
        except sqlite3.IntegrityError:
            raise ErreurMetier("Cette adresse e-mail est déjà utilisée par un autre compte.") from None

    def changer_mot_de_passe(self, acteur: CompteResponsable, mot_de_passe_hache: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET motdepassehash = ? WHERE idpersonne = ?", (mot_de_passe_hache, acteur.id))
            tracer(cx, acteur, "sécurité", "mot de passe", "Changement du mot de passe")

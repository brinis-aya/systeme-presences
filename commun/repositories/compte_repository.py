"""Comptes : personne -> utilisateur -> rôle (étudiant, enseignant, responsable, administrateur)."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot

TABLES_ROLE = {"etudiant": "etudiant", "enseignant": "enseignant", "responsable": "responsabledepartement", "administrateur": "administrateur"}
SANS_MOT_DE_PASSE = "NON_CONFIGURE"          # aucun mot de passe ne correspond : connexion toujours refusée


def creer_personne(cx: sqlite3.Connection, nom: str, prenom: str, email: str | None = None, telephone: str | None = None) -> int:
    return cx.execute("INSERT INTO personne(nom, prenom, email, telephone) VALUES (?, ?, ?, ?)", (nom, prenom, email or None, telephone or None)).lastrowid


def creer_utilisateur(cx: sqlite3.Connection, login: str, mot_de_passe_hache: str, nom: str, prenom: str, email: str | None = None,
                      *, statut: str = "ACTIF") -> int:
    id_ = creer_personne(cx, nom, prenom, email)
    cx.execute("INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut) VALUES (?, ?, ?, ?)", (id_, login, mot_de_passe_hache, statut))
    return id_


class CompteRepository(Depot):
    def trouver(self, role: str, login: str, *, ignorer_casse: bool = False) -> sqlite3.Row | None:
        """Compte actif de ce rôle (recherche exacte, sensible à la casse par défaut) ; un compte supprimé est introuvable."""
        return self._un(f"""SELECT u.idpersonne AS id, u.login AS username, u.motdepassehash AS mot_de_passe, p.nom, p.prenom, p.email,
                                   u.tentativesechouees, u.dateblocage
                            FROM utilisateur u JOIN personne p USING(idpersonne) JOIN {TABLES_ROLE[role]} r USING(idpersonne)
                            WHERE u.login = ? {"COLLATE NOCASE" if ignorer_casse else ""} AND u.statut = 'ACTIF'""", (login,))

    def existant(self, login: str, email: str | None, sauf_id: int | None = None) -> sqlite3.Row | None:
        """Personne, tous rôles confondus et comptes supprimés compris, qui a déjà cet identifiant ou cet e-mail."""
        return self._un("""SELECT p.idpersonne AS id, lower(u.login) = lower(?) AS meme_login, u.statut
                           FROM personne p LEFT JOIN utilisateur u USING(idpersonne)
                           WHERE (lower(u.login) = lower(?) OR lower(p.email) = lower(?)) AND p.idpersonne IS NOT ?""",
                        (login, login, email or None, sauf_id))

    def mettre_a_jour_mot_de_passe(self, id_: int, mot_de_passe_hache: str) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE utilisateur SET motdepassehash = ? WHERE idpersonne = ?", (mot_de_passe_hache, id_))

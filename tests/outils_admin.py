"""Outils communs aux tests de l'application Administrateur."""
from __future__ import annotations

from commun.database.connexion import connecter
from commun.models.compte import CompteAdministrateur
from commun.repositories.compte_repository import TABLES_ROLE
from commun.utils.securite import hacher_mot_de_passe

ADMIN = CompteAdministrateur(90, "admin")          # présent dans le jeu de données (conftest) : historiqueaction.idutilisateur


def chemin_de(bd) -> str:
    return bd.execute("PRAGMA database_list").fetchone()[2]


def fabrique(bd):
    """Fabrique de connexions vers la même base que la connexion de test."""
    chemin = chemin_de(bd)
    return lambda: connecter(chemin)


def creer_compte(bd, role, login, hache="h", nom="N", prenom="P", id_=None, statut="ACTIF") -> int:
    """Ligne personne + utilisateur + rôle (un étudiant a son matricule pour identifiant)."""
    id_ = bd.execute("INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (?,?,?,?)", (id_, nom, prenom, f"{login}@compte.dz")).lastrowid
    bd.execute("INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut) VALUES (?,?,?,?)", (id_, login, hache, statut))
    bd.execute(f"INSERT INTO {TABLES_ROLE[role]}(idpersonne) VALUES (?)" if role != "etudiant" else "INSERT INTO etudiant VALUES (?,?)",
               (id_,) if role != "etudiant" else (id_, login))
    bd.commit()
    return id_


def creer_admin(bd, username="admin", mdp="S3cret!admin"):
    return creer_compte(bd, "administrateur", username, hacher_mot_de_passe(mdp, iterations=1000), nom=username, prenom="")


def actions(bd) -> list[tuple]:
    return [tuple(r) for r in bd.execute("SELECT action, detail FROM historiqueaction ORDER BY idaction")]

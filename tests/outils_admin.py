"""Outils communs aux tests de l'application Administrateur."""
from __future__ import annotations

from commun.database.connexion import connecter
from commun.models.compte import CompteAdministrateur
from commun.utils.securite import hacher_mot_de_passe

ADMIN = CompteAdministrateur(1, "admin")


def chemin_de(bd) -> str:
    return bd.execute("PRAGMA database_list").fetchone()[2]


def fabrique(bd):
    """Fabrique de connexions vers la même base que la connexion de test."""
    chemin = chemin_de(bd)
    return lambda: connecter(chemin)


def creer_admin(bd, username="admin", mdp="S3cret!admin", id_=1):
    bd.execute("INSERT INTO administrateur(id, username, mot_de_passe) VALUES (?,?,?)",
               (id_, username, hacher_mot_de_passe(mdp, iterations=1000)))
    bd.commit()


def actions(bd) -> list[tuple]:
    return [tuple(r) for r in bd.execute("SELECT action, objet, detail FROM historique_action ORDER BY id")]

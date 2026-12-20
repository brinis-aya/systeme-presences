"""Définit le mot de passe d'un compte Responsable, toujours haché (jamais en clair dans la base).

Usage :
    python -m commun.database.definir_mot_de_passe [identifiant]

Le mot de passe est demandé sans être affiché, puis confirmé. Il est écrit dans la base que lit
l'application : Supabase si DATABASE_URL est définie (fichier .env), sinon la base SQLite locale.
Écrire « motdepasse-test » directement dans la colonne mot_de_passe ne fonctionne pas : la connexion attend un
hachage produit par hacher_mot_de_passe.
"""
from __future__ import annotations

import getpass
import sys
from typing import Callable

from commun.database.connexion import connecter
from commun.utils.securite import hacher_mot_de_passe


def definir(username: str, mot_de_passe: str, fabrique_connexion: Callable = connecter) -> bool:
    """Enregistre le hachage du mot de passe. Renvoie False si le compte n'existe pas."""
    mot_de_passe = (mot_de_passe or "").strip()          # même nettoyage que l'écran de connexion
    if not mot_de_passe:
        raise ValueError("Le mot de passe ne peut pas être vide.")
    cx = fabrique_connexion()
    try:
        with cx:
            curseur = cx.execute(
                "UPDATE responsable SET mot_de_passe = ? WHERE username = ?",
                (hacher_mot_de_passe(mot_de_passe), (username or "").strip()),
            )
            return curseur.rowcount == 1
    finally:
        cx.close()


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    username = argv[0] if argv else input("Identifiant du responsable : ")
    mot_de_passe = getpass.getpass("Nouveau mot de passe (non affiché) : ")
    if mot_de_passe != getpass.getpass("Confirmer le mot de passe : "):
        print("Les deux saisies ne correspondent pas. Rien n'a été modifié.")
        return 1
    try:
        enregistre = definir(username, mot_de_passe)
    except ValueError as erreur:
        print(erreur)
        return 1
    if not enregistre:
        print(f"Aucun responsable nommé « {username.strip()} » dans la base.")
        return 1
    print("Mot de passe enregistré (haché).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

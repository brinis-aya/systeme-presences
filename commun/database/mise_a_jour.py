"""Mise à jour d'une base existante vers le schéma courant, sans perte de données.

Usage :  python -m commun.database.mise_a_jour [--chemin FICHIER] [--creer-admin IDENTIFIANT]

Rejoue la partie « ADMINISTRATION » de schema.sql (uniquement des CREATE ... IF NOT EXISTS) dans une
seule transaction : les tables d'origine et leurs données ne sont jamais modifiées.
Relancer la commande ne change rien. Une copie de sauvegarde est faite avant toute modification.
"""
from __future__ import annotations

import argparse
import getpass
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from commun.database.connexion import chemin_base, connecter
from commun.database.init_db import SCHEMA

MARQUEUR = "-- ==== ADMINISTRATION (idempotent) ===="

def bloc_administration() -> str:
    texte = SCHEMA.read_text(encoding="utf-8")
    if MARQUEUR not in texte:
        raise RuntimeError(f"Marqueur introuvable dans {SCHEMA.name} : {MARQUEUR}")
    return texte.split(MARQUEUR, 1)[1]


def mettre_a_jour(connexion: sqlite3.Connection) -> list[str]:
    """Applique la mise à jour sur une connexion ouverte. Retourne les tables et vues créées."""
    avant = {r[0] for r in connexion.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
    connexion.executescript("BEGIN;\n" + bloc_administration() + "\nCOMMIT;")
    apres = [r[0] for r in connexion.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view') ORDER BY rowid")]
    return [n for n in apres if n not in avant]


def sauvegarder(chemin: Path) -> Path:
    copie = chemin.with_name(f"{chemin.stem}.avant-mise-a-jour-{datetime.now():%Y%m%d-%H%M%S}{chemin.suffix}")
    source, cible = sqlite3.connect(chemin), sqlite3.connect(copie)
    try:
        source.backup(cible)          # copie cohérente, y compris les pages encore dans le fichier WAL
    finally:
        source.close()
        cible.close()
    return copie


def tables_administration() -> set[str]:
    """Noms des tables et vues que la partie ADMINISTRATION de schema.sql doit créer."""
    return set(re.findall(r"CREATE (?:TABLE|VIEW) IF NOT EXISTS (\w+)", bloc_administration()))


def a_jour(connexion: sqlite3.Connection) -> bool:
    existants = {r[0] for r in connexion.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
    return tables_administration() <= existants


def assurer_a_jour(chemin: Path) -> Path | None:
    """Au lancement d'une application : si la base n'a pas les tables de la version courante, sauvegarde puis
    mise à jour additive (rien d'existant n'est modifié). Retourne le chemin de la sauvegarde, ou None si rien à faire."""
    if not chemin.exists():
        raise FileNotFoundError(f"Base introuvable : {chemin}. Créez-la avec : python -m commun.database.init_db")
    cx = connecter(chemin)
    try:
        if a_jour(cx):
            return None
    finally:
        cx.close()
    copie = sauvegarder(chemin)
    cx = connecter(chemin)
    try:
        mettre_a_jour(cx)
    finally:
        cx.close()
    return copie


def main() -> None:
    p = argparse.ArgumentParser(description="Met à jour la base des présences vers le schéma courant.")
    p.add_argument("--chemin", help="Base à mettre à jour (défaut : data/presences.db)")
    p.add_argument("--creer-admin", metavar="IDENTIFIANT", help="crée ensuite un compte administrateur (mot de passe demandé)")
    a = p.parse_args()
    chemin = Path(a.chemin) if a.chemin else chemin_base()
    if not chemin.exists():
        raise SystemExit(f"Base introuvable : {chemin}. Créez-la avec : python -m commun.database.init_db")
    print(f"Sauvegarde : {sauvegarder(chemin)}")
    cx = connecter(chemin)
    try:
        ajouts = mettre_a_jour(cx)
    finally:
        cx.close()
    print("Tables et vues créées : " + (", ".join(ajouts) if ajouts else "aucune (déjà à jour)"))
    if a.creer_admin:
        from app_admin.services.authentification_service import AuthentificationAdminService
        from commun.repositories.administrateur_repository import AdministrateurRepository
        mdp = getpass.getpass("Mot de passe du nouvel administrateur : ")
        if len(mdp) < 8 or mdp != getpass.getpass("Confirmation : "):
            raise SystemExit("Mot de passe refusé : 8 caractères minimum et confirmation identique.")
        AuthentificationAdminService(AdministrateurRepository(lambda: connecter(chemin))).creer_compte(a.creer_admin, mdp)
        print(f"Administrateur « {a.creer_admin} » créé.")


if __name__ == "__main__":
    main()

"""Mise à jour d'une base existante vers le schéma courant, sans perte de données.

Usage :  python -m commun.database.mise_a_jour [--chemin FICHIER] [--du AAAA-MM-JJ] [--semaines N] [--creer-admin IDENTIFIANT]

Base à l'ancien format : convertie dans un fichier neuf (voir conversion.py), vérifiée, puis mise à la place de l'ancienne.
Base au format courant : seuls les colonnes, index et déclencheurs manquants sont ajoutés. Une sauvegarde est faite dans tous les cas.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path

from commun.database.connexion import chemin_base, connecter, est_ancien_format, minutes_manquantes
from commun.database.conversion import Conversion
from commun.database.init_db import SCHEMA, creer_base

MARQUEUR = "-- ==== COMPLEMENTS (idempotent) ===="


def autoriser_retard_depasse(connexion: sqlite3.Connection) -> None:
    """SQLite ne modifie pas une contrainte CHECK : la table du journal est recréée, ses lignes sont recopiées."""
    definition = connexion.execute("SELECT sql FROM sqlite_master WHERE name = 'tentativeacces'").fetchone()[0]
    if "RETARD_DEPASSE" in definition:
        return
    schema = SCHEMA.read_text(encoding="utf-8")
    debut = schema.index("CREATE TABLE tentativeacces")
    table = schema[debut:schema.index("\n);", debut) + 3].replace("tentativeacces", "tentativeacces_neuve", 1)
    connexion.executescript(f"""BEGIN;
{table}
INSERT INTO tentativeacces_neuve SELECT * FROM tentativeacces;
DROP TABLE tentativeacces;
ALTER TABLE tentativeacces_neuve RENAME TO tentativeacces;
COMMIT;""")


def completer(connexion: sqlite3.Connection) -> None:
    """Ajoute les colonnes de correction manquantes, puis rejoue les index et déclencheurs de schema.sql."""
    with connexion:
        for colonne in minutes_manquantes(connexion):
            connexion.execute(f"ALTER TABLE correction ADD COLUMN {colonne} INTEGER CHECK ({colonne} >= 0)")
    autoriser_retard_depasse(connexion)     # avant les compléments : ils recréent index et déclencheurs
    connexion.executescript("BEGIN;\n" + SCHEMA.read_text(encoding="utf-8").split(MARQUEUR, 1)[1] + "\nCOMMIT;")


def sauvegarder(chemin: Path) -> Path:
    copie = chemin.with_name(f"{chemin.stem}.avant-mise-a-jour-{datetime.now():%Y%m%d-%H%M%S}{chemin.suffix}")
    source, cible = sqlite3.connect(chemin), sqlite3.connect(copie)
    try:
        source.backup(cible)          # copie cohérente, y compris les pages encore dans le fichier WAL
    finally:
        source.close()
        cible.close()
    return copie


def convertir(chemin: Path, *, du: date | None = None, semaines: int = 1) -> list[str]:
    """Remplace la base à l'ancien format par sa conversion. En cas d'erreur, la base d'origine reste en place."""
    neuve = chemin.with_name(chemin.stem + ".conversion" + chemin.suffix)
    creer_base(neuve, force=True)
    source, cible = connecter(chemin), connecter(neuve)
    try:
        compte_rendu = Conversion(source, cible, du=du or date.today(), semaines=semaines).lancer()
    finally:
        source.close()
        cible.close()
    # le journal WAL disparaît quand la dernière connexion se ferme : s'il reste, une application utilise encore la base
    if Path(f"{chemin}-wal").exists():
        raise RuntimeError(f"La base {chemin} est utilisée par une application : fermez-la puis relancez la commande.")
    os.replace(neuve, chemin)
    return compte_rendu


def mettre_a_jour(chemin: Path, *, du: date | None = None, semaines: int | None = None) -> list[str]:
    cx = connecter(chemin)
    try:
        ancienne = est_ancien_format(cx)
        if not ancienne:
            completer(cx)
    finally:
        cx.close()
    if ancienne:
        return convertir(chemin, du=du, semaines=semaines or 1)
    ignorees = ["ATTENTION --du et --semaines ignorés : la conversion ne se fait qu'une fois. Pour la refaire, remettez d'abord en place "
                "la sauvegarde faite avant la conversion."] if du or semaines else []
    return ["Base déjà au format courant : colonnes, index et déclencheurs vérifiés."] + ignorees


def _creer_admin(chemin: Path, login: str) -> None:
    from app_admin.services.authentification_service import AuthentificationAdminService
    from commun.repositories.administrateur_repository import AdministrateurRepository
    nom, prenom, email = (input(f"{t} : ").strip() for t in ("Nom", "Prénom", "E-mail"))
    mdp = getpass.getpass("Mot de passe du nouvel administrateur : ")
    if len(mdp) < 8 or mdp != getpass.getpass("Confirmation : "):
        raise SystemExit("Mot de passe refusé : 8 caractères minimum et confirmation identique.")
    try:
        AuthentificationAdminService(AdministrateurRepository(lambda: connecter(chemin))).creer_compte(login, mdp, nom, prenom, email)
    except ValueError as e:
        raise SystemExit(f"Compte refusé : {e}") from None
    print(f"Administrateur « {login} » créé.")


def main() -> None:
    p = argparse.ArgumentParser(description="Met à jour la base des présences vers le schéma courant.")
    p.add_argument("--chemin", help="Base à mettre à jour (défaut : data/presences.db)")
    p.add_argument("--du", type=date.fromisoformat, help="premier jour des séances datées (AAAA-MM-JJ, défaut : aujourd'hui)")
    p.add_argument("--semaines", type=int, help="nombre de semaines de séances à créer (défaut : 1)")
    p.add_argument("--creer-admin", metavar="IDENTIFIANT", help="crée ensuite un compte administrateur (informations demandées)")
    a = p.parse_args()
    chemin = Path(a.chemin) if a.chemin else chemin_base()
    if not chemin.exists():
        raise SystemExit(f"Base introuvable : {chemin}. Créez-la avec : python -m commun.database.init_db")
    print(f"Sauvegarde : {sauvegarder(chemin)}")
    try:
        print("\n".join(mettre_a_jour(chemin, du=a.du, semaines=a.semaines)))
    except (RuntimeError, OSError) as e:
        raise SystemExit(str(e)) from None
    if a.creer_admin:
        _creer_admin(chemin, a.creer_admin)


if __name__ == "__main__":
    main()

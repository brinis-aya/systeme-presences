"""Connexion SQLite partagée par les deux applications.

Chaque connexion applique les mêmes réglages : clés étrangères actives (SQLite
les désactive par défaut) et attente de 5 s si l'autre application écrit.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CHEMIN_PAR_DEFAUT = RACINE / "data" / "presences.db"
VARIABLE_ENV = "PRESENCES_DB"


def chemin_base() -> Path:
    """Chemin de la base : variable d'environnement PRESENCES_DB, sinon data/presences.db."""
    return Path(os.environ.get(VARIABLE_ENV, CHEMIN_PAR_DEFAUT))


def connecter(chemin: str | os.PathLike | None = None) -> sqlite3.Connection:
    """Ouvre une connexion configurée. La base doit déjà exister (voir init_db)."""
    cible = Path(chemin) if chemin else chemin_base()
    if not cible.exists():
        raise FileNotFoundError(
            f"Base introuvable : {cible}. Créez-la avec : python -m commun.database.init_db"
        )
    connexion = sqlite3.connect(cible, timeout=5)
    connexion.row_factory = sqlite3.Row
    connexion.execute("PRAGMA foreign_keys = ON")
    connexion.execute("PRAGMA busy_timeout = 5000")
    return connexion


def est_ancien_format(connexion: sqlite3.Connection) -> bool:
    """Base d'avant le schéma « personne / utilisateur » (tables responsable, rapport... sans table personne)."""
    tables = {r[0] for r in connexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    return "personne" not in tables and "etudiant" in tables


def minutes_manquantes(connexion: sqlite3.Connection) -> list[str]:
    """Colonnes de `correction` ajoutées après la première version du schéma, absentes de cette base."""
    presentes = {r[1] for r in connexion.execute("PRAGMA table_info(correction)")}
    return [c for c in ("ancienminutes", "nouveauminutes") if c not in presentes]


def exiger_format_courant() -> None:
    """Au lancement d'une application : arrêt avec la commande à taper si la base n'a pas été convertie."""
    if not chemin_base().exists():
        return                                    # l'application affiche déjà « base introuvable »
    connexion = connecter()
    try:
        if est_ancien_format(connexion):
            raise SystemExit(f"La base {chemin_base()} est à l'ancien format. Convertissez-la, une seule fois "
                             "(une sauvegarde est faite d'abord), avec le premier jour des cours et le nombre de semaines :\n"
                             f'  python -m commun.database.mise_a_jour --chemin "{chemin_base()}" --du AAAA-MM-JJ --semaines N')
        if minutes_manquantes(connexion):
            raise SystemExit(f"Il manque des colonnes à la base {chemin_base()}. Complétez-la (une sauvegarde est faite d'abord) :\n"
                             f'  python -m commun.database.mise_a_jour --chemin "{chemin_base()}"')
    finally:
        connexion.close()

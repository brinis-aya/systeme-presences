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

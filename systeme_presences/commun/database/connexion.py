"""Connexion à la base de données, partagée par les deux applications.

Deux modes, choisis automatiquement :

  * Postgres / Supabase (production) : actif dès que la variable d'environnement
    DATABASE_URL (ou SUPABASE_DB_URL) est définie et qu'aucun chemin de fichier n'est
    passé explicitement à connecter(). C'est le mode utilisé par `python -m app_responsable`.
  * SQLite (tests, développement hors-ligne) : actif quand un chemin de fichier est
    passé explicitement à connecter(chemin=...), comme le font les fixtures de tests
    (voir tests/conftest.py) — quel que soit l'environnement. C'est aussi le mode de
    secours si aucune variable d'environnement Postgres n'est définie.

Les deux connexions exposent la même interface utilisée par les repositories :
`cx.execute(sql, params).fetchone()/.fetchall()`, avec des lignes accessibles par nom
de colonne (`ligne["colonne"]`), et `with cx:` pour une transaction qui commit/rollback.
Les requêtes des repositories utilisent `?` comme marqueur de paramètre (écriture SQLite) ;
en mode Postgres, ConnexionPostgres traduit automatiquement `?` -> `%s` avant exécution.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any, Sequence

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

RACINE = Path(__file__).resolve().parents[2]
CHEMIN_PAR_DEFAUT = RACINE / "data" / "presences.db"
VARIABLE_ENV = "PRESENCES_DB"
VARIABLES_ENV_POSTGRES = ("DATABASE_URL", "SUPABASE_DB_URL")


def chemin_base() -> Path:
    """Chemin de la base SQLite : variable d'environnement PRESENCES_DB, sinon data/presences.db."""
    return Path(os.environ.get(VARIABLE_ENV, CHEMIN_PAR_DEFAUT))


def url_postgres() -> str | None:
    """URL de connexion Postgres/Supabase si l'une des variables d'environnement est définie."""
    for variable in VARIABLES_ENV_POSTGRES:
        valeur = os.environ.get(variable)
        if valeur:
            return valeur
    return None


class ConnexionPostgres:
    """Enveloppe une connexion psycopg2 pour offrir la même interface que sqlite3.Connection
    telle qu'utilisée dans ce projet (cx.execute(...).fetchone()/.fetchall(), with cx:).
    """

    def __init__(self, connexion_brute):
        self._cx = connexion_brute

    @staticmethod
    def _traduire(sql: str) -> str:
        return sql.replace("?", "%s")

    def execute(self, sql: str, params: Sequence[Any] = ()):
        curseur = self._cx.cursor()
        curseur.execute(self._traduire(sql), tuple(params))
        return curseur

    def commit(self) -> None:
        self._cx.commit()

    def rollback(self) -> None:
        self._cx.rollback()

    def close(self) -> None:
        self._cx.close()

    def __enter__(self):
        self._cx.__enter__()
        return self

    def __exit__(self, *exc):
        return self._cx.__exit__(*exc)


def _connecter_postgres(url: str) -> ConnexionPostgres:
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError as exc:
        raise ImportError(
            "psycopg2-binary est requis pour se connecter à Supabase/Postgres. "
            "Installez les dépendances : pip install -r requirements.txt"
        ) from exc
    # DictCursor (pas RealDictCursor) : les lignes (DictRow) se comportent comme sqlite3.Row,
    # accessibles à la fois par position (r[0], tuple(r)) et par nom de colonne (r["col"]) —
    # exactement ce qu'utilisent les repositories existants (écrits pour sqlite3.Row).
    brute = psycopg2.connect(url, cursor_factory=psycopg2.extras.DictCursor)
    return ConnexionPostgres(brute)


def connecter(chemin: str | os.PathLike | None = None) -> sqlite3.Connection | ConnexionPostgres:
    """Ouvre une connexion configurée.

    - Si `chemin` est fourni explicitement (tests, scripts de migration) : SQLite sur ce fichier,
      qui doit déjà exister (voir init_db).
    - Sinon, si DATABASE_URL / SUPABASE_DB_URL est définie : connexion Postgres/Supabase.
    - Sinon : SQLite sur le chemin par défaut (comportement d'origine, hors-ligne).
    """
    if chemin is None:
        url = url_postgres()
        if url:
            return _connecter_postgres(url)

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

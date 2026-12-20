"""Création des tables dans Supabase/Postgres à partir de schema_postgres.sql.

Usage :
    python -m commun.database.init_db_pg

Nécessite DATABASE_URL (ou SUPABASE_DB_URL) dans l'environnement ou un fichier .env
(voir .env.example). Contrairement à init_db.py (SQLite), ce script ne gère pas de
suppression automatique : si les tables existent déjà, Postgres lèvera une erreur
« relation already exists » — exécutez d'abord les DROP TABLE nécessaires vous-même
si vous voulez repartir d'une base Supabase vide.
"""
from __future__ import annotations

from pathlib import Path

from commun.database.connexion import url_postgres

SCHEMA = Path(__file__).with_name("schema_postgres.sql")


def creer_schema() -> None:
    url = url_postgres()
    if not url:
        raise RuntimeError(
            "DATABASE_URL (ou SUPABASE_DB_URL) n'est pas définie. "
            "Renseignez-la dans votre .env (voir .env.example)."
        )
    import psycopg2
    brute = psycopg2.connect(url)
    try:
        with brute.cursor() as curseur:
            curseur.execute(SCHEMA.read_text(encoding="utf-8"))
        brute.commit()
    finally:
        brute.close()
    print("Schéma créé sur Supabase/Postgres.")


def main() -> None:
    creer_schema()


if __name__ == "__main__":
    main()

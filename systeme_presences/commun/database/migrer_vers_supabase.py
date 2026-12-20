"""Copie les données réelles de data/presences.db (SQLite) vers Supabase/Postgres.

Usage :
    python -m commun.database.migrer_vers_supabase [--chemin-sqlite data/presences.db]

Prérequis :
  1. Le schéma doit déjà exister côté Supabase : python -m commun.database.init_db_pg
  2. DATABASE_URL (ou SUPABASE_DB_URL) définie dans l'environnement / .env

Ce script ne fabrique aucune donnée : il lit exactement ce qui est dans la base SQLite
existante (issue de la migration OrientDB) et le réinsère tel quel côté Postgres, table
par table, dans l'ordre des dépendances (FK). Il est rejoué-sûr : chaque table est vidée
(TRUNCATE ... CASCADE) juste avant sa propre réinsertion, jamais les autres, donc relancer
le script après une interruption ne duplique rien et ne touche pas les tables déjà traitées
dans une exécution ultérieure séparée.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from commun.database.connexion import chemin_base, url_postgres
from commun.database.identifiants_pg import reparer_identifiants

# Ordre des tables : respecte les clés étrangères (une table après celles qu'elle référence).
TABLES = [
    "niveau", "specialite", "matiere", "salle", "type_seance",
    "responsable", "enseignant", "etudiant", "liste", "liste_etudiant",
    "seance", "rapport", "presence",
]


def _colonnes(cx_sqlite: sqlite3.Connection, table: str) -> list[str]:
    return [r[1] for r in cx_sqlite.execute(f"PRAGMA table_info({table})")]


def migrer(chemin_sqlite: Path) -> None:
    url = url_postgres()
    if not url:
        raise RuntimeError("DATABASE_URL (ou SUPABASE_DB_URL) n'est pas définie.")
    if not chemin_sqlite.exists():
        raise FileNotFoundError(f"Base SQLite introuvable : {chemin_sqlite}")

    import psycopg2
    cx_sqlite = sqlite3.connect(chemin_sqlite)
    cx_sqlite.row_factory = sqlite3.Row
    cx_pg = psycopg2.connect(url)

    try:
        for table in TABLES:
            colonnes = _colonnes(cx_sqlite, table)
            lignes = cx_sqlite.execute(f"SELECT {', '.join(colonnes)} FROM {table}").fetchall()
            with cx_pg.cursor() as curseur:
                curseur.execute(f"TRUNCATE {table} CASCADE")
                if lignes:
                    marqueurs = ", ".join(["%s"] * len(colonnes))
                    requete = f"INSERT INTO {table} ({', '.join(colonnes)}) VALUES ({marqueurs})"
                    curseur.executemany(requete, [tuple(l) for l in lignes])
                # Les colonnes id sont fournies explicitement (ids d'origine conservés) ;
            cx_pg.commit()
            print(f"{table} : {len(lignes)} ligne(s) migrée(s).")
        # ids copiés tels quels : on ajoute l'auto-incrément et on recale chaque séquence sur le max
        modifiees = reparer_identifiants(cx_pg)
        cx_pg.commit()
        if modifiees:
            print("Auto-incrément ajouté aux tables : " + ", ".join(modifiees))
    finally:
        cx_sqlite.close()
        cx_pg.close()
    print("Migration terminée.")


def main() -> None:
    p = argparse.ArgumentParser(description="Migre data/presences.db (SQLite) vers Supabase/Postgres.")
    p.add_argument("--chemin-sqlite", default=None, help="Chemin de la base SQLite source (défaut : data/presences.db)")
    a = p.parse_args()
    migrer(Path(a.chemin_sqlite) if a.chemin_sqlite else chemin_base())


if __name__ == "__main__":
    main()

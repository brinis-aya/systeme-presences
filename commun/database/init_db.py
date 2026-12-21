"""Création de la base SQLite à partir de schema.sql.

Usage :  python -m commun.database.init_db [--chemin FICHIER] [--force]
Refuse d'écraser une base existante sans --force.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from commun.database.connexion import chemin_base

SCHEMA = Path(__file__).with_name("schema.sql")


def creer_base(chemin: str | Path | None = None, *, force: bool = False, schema: Path = SCHEMA) -> Path:
    cible = Path(chemin) if chemin else chemin_base()
    if cible.exists():
        if not force:
            raise FileExistsError(f"{cible} existe déjà (utilisez --force pour la recréer).")
        for suffixe in ("", "-wal", "-shm"):
            Path(str(cible) + suffixe).unlink(missing_ok=True)
    cible.parent.mkdir(parents=True, exist_ok=True)

    connexion = sqlite3.connect(cible)
    try:
        connexion.executescript("BEGIN;\n" + schema.read_text(encoding="utf-8") + "\nCOMMIT;")     # tout ou rien
        mode = connexion.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if mode.lower() != "wal":
            raise RuntimeError(f"Mode WAL non activé (mode obtenu : {mode}).")
        connexion.commit()
    finally:
        connexion.close()
    return cible


def main() -> None:
    parseur = argparse.ArgumentParser(description="Crée la base SQLite des présences.")
    parseur.add_argument("--chemin", help="Fichier cible (défaut : data/presences.db)")
    parseur.add_argument("--force", action="store_true", help="Recrée la base si elle existe")
    args = parseur.parse_args()
    print(f"Base créée : {creer_base(args.chemin, force=args.force)}")


if __name__ == "__main__":
    main()

"""Corrige une base Postgres/Supabase existante : ajoute l'auto-incrément aux colonnes id (à lancer une fois).

Usage :
    python -m commun.database.reparer_identifiants

Utilise DATABASE_URL (fichier .env). Sans effet si les identités existent déjà.
"""
from __future__ import annotations

import sys

from commun.database.connexion import url_postgres
from commun.database.identifiants_pg import reparer_identifiants


def main() -> int:
    url = url_postgres()
    if not url:
        print("DATABASE_URL n'est pas définie (fichier .env).")
        return 1
    import psycopg2
    connexion = psycopg2.connect(url)
    try:
        modifiees = reparer_identifiants(connexion)
        connexion.commit()
    finally:
        connexion.close()
    if modifiees:
        print("Identifiants corrigés : " + ", ".join(modifiees))
    else:
        print("Identifiants déjà corrects, rien à modifier.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

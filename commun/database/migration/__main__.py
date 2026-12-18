"""python -m commun.database.migration --export data/exports_orientdb/presences_rar.json [--db FICHIER] [--force]"""
import argparse
import sys
from pathlib import Path

from commun.database.connexion import RACINE
from commun.database.migration.importer import importer
from commun.database.migration.rapport import generer
from commun.database.migration.verification import verifier


def main() -> int:
    p = argparse.ArgumentParser(description="Importe l'export OrientDB dans SQLite, vérifie et écrit le rapport.")
    p.add_argument("--export", default=str(RACINE / "data/exports_orientdb/presences_rar.json"))
    p.add_argument("--db", default=None)
    p.add_argument("--rapport", default=str(RACINE / "data/rapport_migration.md"))
    p.add_argument("--force", action="store_true", help="recrée la base si elle n'est pas vide")
    a = p.parse_args()
    try:
        journal = importer(a.export, a.db, force=a.force)
    except RuntimeError as e:
        print(f"Refusé : {e}")
        return 2
    res = verifier(a.export, a.db, journal=journal)
    rapport = generer(a.export, a.db, journal, res, a.rapport)
    print(f"Rapport : {rapport}")
    for c in res["controles"]:
        print(("OK  " if c["ok"] else "ECHEC"), c["nom"], "-", c["detail"])
    print(f"{len(journal.anomalies)} anomalie(s) dont {len(journal.erreurs())} erreur(s) ; {len(journal.normalisations)} normalisation(s)")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

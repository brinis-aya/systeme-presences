"""Évolution de la base : statut « retard », détails de présence et journal des modifications.

Usage :  python -m commun.database.evolution_retard [--chemin FICHIER]

- Sauvegarde la base avant toute modification (dossier data/sauvegardes/).
- Reconstruit la table presence (SQLite ne permet pas de modifier un CHECK) en conservant
  toutes les lignes ; les colonnes de presence ne changent pas.
- Crée presence_detail et presence_journal si elles n'existent pas.
- Idempotent : relancer le script sur une base déjà à jour ne fait rien.
"""
from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path

from commun.database.connexion import chemin_base

NOUVEAU_CHECK = "'present','absent','retard'"

SQL_PRESENCE = f"""
CREATE TABLE presence (
    rapport_id   INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    statut       TEXT NOT NULL CHECK (statut IN ({NOUVEAU_CHECK})),
    PRIMARY KEY (rapport_id, etudiant_id)
) WITHOUT ROWID;
CREATE INDEX idx_presence_etudiant ON presence(etudiant_id);
"""

SQL_DETAIL = """
CREATE TABLE IF NOT EXISTS presence_detail (
    rapport_id     INTEGER NOT NULL,
    etudiant_id    INTEGER NOT NULL,
    minutes_retard INTEGER CHECK (minutes_retard IS NULL OR minutes_retard > 0),
    heure_badge    TEXT,
    source         TEXT NOT NULL DEFAULT 'badge' CHECK (source IN ('badge','manuel')),
    PRIMARY KEY (rapport_id, etudiant_id),
    FOREIGN KEY (rapport_id, etudiant_id) REFERENCES presence(rapport_id, etudiant_id) ON DELETE CASCADE
) WITHOUT ROWID;
"""

SQL_JOURNAL = """
CREATE TABLE IF NOT EXISTS presence_journal (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    rapport_id        INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id       INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    enseignant_id     INTEGER REFERENCES enseignant(id) ON DELETE SET NULL,
    ancien_statut     TEXT CHECK (ancien_statut IS NULL OR ancien_statut IN ('present','absent','retard')),
    ancien_minutes    INTEGER,
    nouveau_statut    TEXT NOT NULL CHECK (nouveau_statut IN ('present','absent','retard')),
    nouveau_minutes   INTEGER,
    motif             TEXT,
    date_modification TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_journal_rapport    ON presence_journal(rapport_id, etudiant_id);
CREATE INDEX IF NOT EXISTS idx_journal_enseignant ON presence_journal(enseignant_id, date_modification);
"""


def _tables(cx: sqlite3.Connection) -> set[str]:
    return {r[0] for r in cx.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def est_a_jour(chemin: str | Path) -> bool:
    cx = sqlite3.connect(chemin)
    try:
        sql = cx.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='presence'").fetchone()
        return (bool(sql) and "'retard'" in sql[0]
                and {"presence_detail", "presence_journal"} <= _tables(cx))
    finally:
        cx.close()


def sauvegarder(chemin: Path) -> Path:
    """Copie cohérente de la base (compatible WAL) dans data/sauvegardes/."""
    dossier = chemin.parent / "sauvegardes"
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / f"{chemin.stem}_avant_retard_{datetime.now():%Y%m%d_%H%M%S}{chemin.suffix}"
    source = sqlite3.connect(chemin)
    copie = sqlite3.connect(cible)
    try:
        source.backup(copie)
    finally:
        copie.close()
        source.close()
    return cible


def migrer(chemin: str | Path | None = None, *, sauvegarde: bool = True) -> dict:
    """Applique l'évolution. Retourne un petit rapport (sauvegarde, lignes conservées, déjà à jour)."""
    cible = Path(chemin) if chemin else chemin_base()
    if not cible.exists():
        raise FileNotFoundError(f"Base introuvable : {cible}")
    if est_a_jour(cible):
        return {"deja_a_jour": True, "sauvegarde": None, "lignes": None}

    copie = sauvegarder(cible) if sauvegarde else None

    cx = sqlite3.connect(cible, timeout=5, isolation_level=None)   # transaction gérée à la main
    try:
        cx.execute("PRAGMA busy_timeout = 5000")
        cx.execute("PRAGMA foreign_keys = OFF")                    # hors transaction, pour reconstruire presence
        avant = cx.execute("SELECT COUNT(*) FROM presence").fetchone()[0]
        cx.execute("BEGIN IMMEDIATE")
        try:
            sql = cx.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='presence'").fetchone()[0]
            if "'retard'" not in sql:
                cx.execute("ALTER TABLE presence RENAME TO presence_ancienne")
                cx.execute("DROP INDEX IF EXISTS idx_presence_etudiant")
                for instruction in [s.strip() for s in SQL_PRESENCE.split(";") if s.strip()]:
                    cx.execute(instruction)
                cx.execute("INSERT INTO presence(rapport_id, etudiant_id, statut) "
                           "SELECT rapport_id, etudiant_id, statut FROM presence_ancienne")
                cx.execute("DROP TABLE presence_ancienne")
            for bloc in (SQL_DETAIL, SQL_JOURNAL):
                for instruction in [s.strip() for s in bloc.split(";") if s.strip()]:
                    cx.execute(instruction)
            apres = cx.execute("SELECT COUNT(*) FROM presence").fetchone()[0]
            if apres != avant:
                raise RuntimeError(f"Lignes de présence perdues : {avant} avant, {apres} après.")
            if cx.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("Violation de clé étrangère après migration.")
            cx.execute("COMMIT")
        except Exception:
            cx.execute("ROLLBACK")
            raise
        finally:
            cx.execute("PRAGMA foreign_keys = ON")
    finally:
        cx.close()
    return {"deja_a_jour": False, "sauvegarde": copie, "lignes": apres}


def main() -> None:
    parseur = argparse.ArgumentParser(description="Ajoute le statut retard, les détails et le journal des présences.")
    parseur.add_argument("--chemin", help="Base à migrer (défaut : variable PRESENCES_DB ou data/presences.db)")
    args = parseur.parse_args()
    rapport = migrer(args.chemin)
    if rapport["deja_a_jour"]:
        print("La base est déjà à jour : rien à faire.")
    else:
        print(f"Migration terminée ({rapport['lignes']} ligne(s) de présence conservée(s)).")
        print(f"Sauvegarde : {rapport['sauvegarde']}")


if __name__ == "__main__":
    main()
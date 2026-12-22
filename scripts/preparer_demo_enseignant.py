"""Prépare une base de TEST pour le tableau de bord Enseignant : data/demo_enseignant.db.

Contenu : le schéma, les données fictives de commun/database/demo.sql, et le compte ayaMEK / AyaTest123
(il reprend l'enseignant n° 1 de la démo pour avoir des séances et des présences à afficher).
La vraie base data/presences.db n'est jamais touchée.

Usage : python -m scripts.preparer_demo_enseignant
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from commun.database.init_db import creer_base
from commun.utils.securite import hacher_mot_de_passe

RACINE = Path(__file__).resolve().parents[1]
CIBLE = RACINE / "data" / "demo_enseignant.db"
DEMO_SQL = RACINE / "commun" / "database" / "demo.sql"


def main() -> None:
    creer_base(CIBLE, force=True)      # ne recrée que ce fichier de test
    cx = sqlite3.connect(CIBLE)
    try:
        cx.executescript(DEMO_SQL.read_text(encoding="utf-8"))
        cx.execute(
            "UPDATE utilisateur SET login = 'ayaMEK', motdepassehash = ? WHERE idpersonne = (SELECT MIN(idpersonne) FROM enseignant)",
            (hacher_mot_de_passe("AyaTest123"),),
        )
        cx.execute("UPDATE personne SET nom = 'MEKEMECHE', prenom = 'Aya', email = 'aya.mekemeche@test.com' "
                   "WHERE idpersonne = (SELECT MIN(idpersonne) FROM enseignant)")
        cx.commit()
    finally:
        cx.close()
    print(f"Base de test créée : {CIBLE}")


if __name__ == "__main__":
    main()
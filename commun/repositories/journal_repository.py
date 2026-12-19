"""Lecture du journal des accès (UC29). Aucune écriture ici : le journal est alimenté par le serveur local
et protégé contre toute modification par des triggers (ES-07)."""
from __future__ import annotations

import sqlite3

from commun.repositories.base import Depot


class JournalRepository(Depot):
    def salles(self) -> list[str]:
        return [r[0] for r in self._lire("SELECT nom FROM salle UNION SELECT salle FROM journal_acces WHERE salle IS NOT NULL ORDER BY 1")]

    def lister(self, *, salle: str = "", du: str = "", au: str = "", personne: str = "", decision: str = "", limite: int = 2000) -> list[sqlite3.Row]:
        motif = f"%{personne}%"
        return self._lire(
            """SELECT horodatage, substr(horodatage, 1, 10) AS date, substr(horodatage, 12, 8) AS heure, uid, type_personne,
                      COALESCE(personne, 'Carte inconnue') AS personne, COALESCE(salle, '—') AS salle, sens, decision, COALESCE(motif, '') AS motif
               FROM journal_acces
               WHERE (? = '' OR salle = ?) AND (? = '' OR substr(horodatage, 1, 10) >= ?) AND (? = '' OR substr(horodatage, 1, 10) <= ?)
                 AND (? = '' OR COALESCE(personne, '') LIKE ? OR uid LIKE ?) AND (? = '' OR decision = ?)
               ORDER BY horodatage DESC, id DESC LIMIT ?""",
            (salle, salle, du, du, au, au, personne, motif, motif, decision, decision, limite))

"""Socle des dépôts : une connexion par opération, fermée à la fin ; écritures dans une transaction."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Callable, Iterator

from commun.database.connexion import connecter


# groupes de la séance s, dans une seule colonne : « G1, G2 »
GROUPES_DE_LA_SEANCE = """(SELECT group_concat(nom, ', ') FROM (SELECT l.nom FROM seanceliste sl JOIN liste l USING(idliste)
                            WHERE sl.idseance = s.idseance ORDER BY l.nom))"""


def maintenant() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def duree(entree: str, sortie: str) -> str:
    """Durée 'HH:MM:SS' entre deux horodatages (presence.dureeeffective)."""
    s = int((datetime.fromisoformat(sortie) - datetime.fromisoformat(entree)).total_seconds())
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


class Depot:
    def __init__(self, fabrique_connexion: Callable[[], sqlite3.Connection] = connecter):
        self._connecter = fabrique_connexion

    def _lire(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        cx = self._connecter()
        try:
            return cx.execute(sql, params).fetchall()
        finally:
            cx.close()

    def _un(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        lignes = self._lire(sql, params)
        return lignes[0] if lignes else None

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Validée à la sortie du bloc, annulée sur exception."""
        cx = self._connecter()
        try:
            with cx:
                yield cx
        finally:
            cx.close()

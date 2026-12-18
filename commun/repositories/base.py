"""Socle des dépôts : une connexion par opération, fermée à la fin ; écritures dans une transaction."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Callable, Iterator

from commun.database.connexion import connecter


# semaine universitaire algérienne : du dimanche au jeudi, puis le samedi
ORDRE_JOURS = ("CASE s.jour WHEN 'Dimanche' THEN 0 WHEN 'Lundi' THEN 1 WHEN 'Mardi' THEN 2 WHEN 'Mercredi' THEN 3 "
               "WHEN 'Jeudi' THEN 4 ELSE 5 END")


def maintenant() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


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

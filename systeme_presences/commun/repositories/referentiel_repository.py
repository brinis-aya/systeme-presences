"""Accès SQL aux référentiels niveau, specialite, matiere et salle (seul endroit où ce SQL est écrit).

Les quatre tables ont la même forme (id, nom UNIQUE) : un seul repository les couvre. Le nom de table
est pris dans une liste fermée, jamais saisi par l'utilisateur.
"""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter
from commun.models.referentiel import Element

TABLES_REFERENTIELLES = ("niveau", "specialite", "matiere", "salle")


MSG_IDENTIFIANT = ("La base n'attribue pas les identifiants : lancez « python -m commun.database.reparer_identifiants » "
                   "(voir README).")
MSG_ECRITURE = "Enregistrement impossible. Vérifiez les données saisies."


def absence_identifiant(exc: BaseException) -> bool:
    """Vrai si la base refuse un INSERT parce que la colonne id n'a pas d'identité (schéma d'origine)."""
    if isinstance(exc, sqlite3.IntegrityError):
        return "NOT NULL constraint failed" in str(exc) and ".id" in str(exc)
    return any(classe.__name__ == "NotNullViolation" for classe in type(exc).__mro__) and '"id"' in str(exc)


def message_ecriture(exc: BaseException) -> str:
    return MSG_IDENTIFIANT if absence_identifiant(exc) else MSG_ECRITURE


def violation_d_unicite(exc: BaseException) -> bool:
    """Vrai seulement pour un doublon (contrainte UNIQUE), sous SQLite ou Postgres."""
    if isinstance(exc, sqlite3.IntegrityError):
        return "UNIQUE constraint failed" in str(exc)
    return any(classe.__name__ == "UniqueViolation" for classe in type(exc).__mro__)   # psycopg2


def violation_d_integrite(exc: BaseException) -> bool:
    """Vrai si l'erreur vient d'une contrainte de la base (unicité, clé étrangère), sous SQLite ou Postgres."""
    if isinstance(exc, sqlite3.IntegrityError):
        return True
    return any(classe.__name__ == "IntegrityError" for classe in type(exc).__mro__)   # psycopg2


class ReferentielRepository:
    def __init__(self, table: str, fabrique_connexion: Callable = connecter):
        if table not in TABLES_REFERENTIELLES:
            raise ValueError(f"Référentiel inconnu : {table!r}")
        self._table = table
        self._connecter = fabrique_connexion

    def lister(self) -> list[Element]:
        cx = self._connecter()
        try:
            return [Element(ligne[0], ligne[1]) for ligne in cx.execute(f"SELECT id, nom FROM {self._table}").fetchall()]
        finally:
            cx.close()

    def ajouter(self, nom: str) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute(f"INSERT INTO {self._table} (nom) VALUES (?)", (nom,))
        finally:
            cx.close()

    def modifier(self, id_element: int, nom: str) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute(f"UPDATE {self._table} SET nom = ? WHERE id = ?", (nom, id_element))
        finally:
            cx.close()

    def supprimer(self, id_element: int) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute(f"DELETE FROM {self._table} WHERE id = ?", (id_element,))
        finally:
            cx.close()

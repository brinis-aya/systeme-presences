"""Accès SQL aux référentiels `niveau` et `specialite` (même structure : id, nom)."""
from __future__ import annotations

import sqlite3

from commun.database.connexion import connecter
from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

_TABLES = {"niveau": "niveau", "specialite": "spécialité"}


class ReferentielRepository(Depot):
    def __init__(self, table: str, fabrique_connexion=None):
        if table not in _TABLES:
            raise ValueError(f"Table non autorisée : {table}")
        super().__init__(fabrique_connexion or connecter)
        self.table, self.objet = table, _TABLES[table]

    def lister(self, texte: str = "") -> list[sqlite3.Row]:
        t = self.table
        return self._lire(
            f"""SELECT x.id, x.nom,
                       (SELECT COUNT(*) FROM liste l WHERE l.{t}_id = x.id) AS groupes,
                       (SELECT COUNT(*) FROM etudiant_actif e WHERE e.{t}_id = x.id) AS etudiants
                FROM {t} x WHERE x.nom LIKE ? ORDER BY x.nom""", (f"%{texte}%",))

    def trouver_par_nom(self, nom: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un(f"SELECT id, nom FROM {self.table} WHERE lower(nom) = lower(?) AND id IS NOT ?", (nom, sauf_id))

    def utilisations(self, id_: int) -> tuple[int, int]:
        """(groupes, étudiants y compris archivés) qui référencent la ligne."""
        r = self._un(f"SELECT (SELECT COUNT(*) FROM liste WHERE {self.table}_id = ?), "
                     f"(SELECT COUNT(*) FROM etudiant WHERE {self.table}_id = ?)", (id_, id_))
        return r[0], r[1]

    def creer(self, acteur: CompteResponsable, nom: str) -> int:
        with self._transaction() as cx:
            id_ = cx.execute(f"INSERT INTO {self.table}(nom) VALUES (?)", (nom,)).lastrowid
            tracer(cx, acteur, "création", self.objet, nom)
            return id_

    def creer_plusieurs(self, acteur: CompteResponsable, noms: list[str]) -> int:
        with self._transaction() as cx:
            cx.executemany(f"INSERT INTO {self.table}(nom) VALUES (?)", [(n,) for n in noms])
            tracer(cx, acteur, "import", self.objet, f"{len(noms)} ligne(s) : " + ", ".join(noms))
        return len(noms)

    def renommer(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            ancien = cx.execute(f"SELECT nom FROM {self.table} WHERE id = ?", (id_,)).fetchone()
            cx.execute(f"UPDATE {self.table} SET nom = ? WHERE id = ?", (nom, id_))
            tracer(cx, acteur, "modification", self.objet, f"{ancien[0] if ancien else id_} -> {nom}")

    def supprimer(self, acteur: CompteResponsable, id_: int) -> None:
        with self._transaction() as cx:
            ancien = cx.execute(f"SELECT nom FROM {self.table} WHERE id = ?", (id_,)).fetchone()
            cx.execute(f"DELETE FROM {self.table} WHERE id = ?", (id_,))
            tracer(cx, acteur, "suppression", self.objet, ancien[0] if ancien else str(id_))

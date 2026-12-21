"""Accès SQL aux référentiels `niveau` et `specialite` (même structure : identifiant, libelle)."""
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
        self.table, self.cle, self.objet = table, f"id{table}", _TABLES[table]

    def lister(self, texte: str = "") -> list[sqlite3.Row]:
        """Étudiants actifs rattachés par leurs groupes : le niveau et la spécialité ne sont portés que par le groupe."""
        return self._lire(
            f"""SELECT x.{self.cle} AS id, x.libelle AS nom,
                       (SELECT COUNT(*) FROM liste l WHERE l.{self.cle} = x.{self.cle}) AS groupes,
                       (SELECT COUNT(DISTINCT a.idetudiant) FROM liste l JOIN appartenance a USING(idliste)
                        JOIN utilisateur u ON u.idpersonne = a.idetudiant WHERE l.{self.cle} = x.{self.cle} AND u.statut = 'ACTIF') AS etudiants
                FROM {self.table} x WHERE x.libelle LIKE ? ORDER BY x.libelle""", (f"%{texte}%",))

    def trouver_par_nom(self, nom: str, sauf_id: int | None = None) -> sqlite3.Row | None:
        return self._un(f"SELECT {self.cle} AS id, libelle AS nom FROM {self.table} WHERE lower(libelle) = lower(?) AND {self.cle} IS NOT ?", (nom, sauf_id))

    def utilisations(self, id_: int) -> tuple[int, int]:
        """(groupes, étudiants actifs) rattachés."""
        r = next(l for l in self.lister() if l["id"] == id_)
        return r["groupes"], r["etudiants"]

    def creer(self, acteur: CompteResponsable, nom: str) -> int:
        with self._transaction() as cx:
            id_ = cx.execute(f"INSERT INTO {self.table}(libelle) VALUES (?)", (nom,)).lastrowid
            tracer(cx, acteur, "création", self.objet, nom)
            return id_

    def creer_plusieurs(self, acteur: CompteResponsable, noms: list[str]) -> int:
        with self._transaction() as cx:
            cx.executemany(f"INSERT INTO {self.table}(libelle) VALUES (?)", [(n,) for n in noms])
            tracer(cx, acteur, "import", self.objet, f"{len(noms)} ligne(s) : " + ", ".join(noms))
        return len(noms)

    def renommer(self, acteur: CompteResponsable, id_: int, nom: str) -> None:
        with self._transaction() as cx:
            ancien = cx.execute(f"SELECT libelle FROM {self.table} WHERE {self.cle} = ?", (id_,)).fetchone()
            cx.execute(f"UPDATE {self.table} SET libelle = ? WHERE {self.cle} = ?", (nom, id_))
            tracer(cx, acteur, "modification", self.objet, f"{ancien[0] if ancien else id_} -> {nom}")

    def supprimer(self, acteur: CompteResponsable, id_: int) -> None:
        with self._transaction() as cx:
            ancien = cx.execute(f"SELECT libelle FROM {self.table} WHERE {self.cle} = ?", (id_,)).fetchone()
            cx.execute(f"DELETE FROM {self.table} WHERE {self.cle} = ?", (id_,))
            tracer(cx, acteur, "suppression", self.objet, ancien[0] if ancien else str(id_))

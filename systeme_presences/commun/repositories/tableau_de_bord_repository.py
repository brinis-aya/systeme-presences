"""Requêtes de lecture du tableau de bord (aucune écriture)."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter

_TABLES_COMPTABLES = {"etudiant", "enseignant", "liste", "seance", "salle"}


class TableauDeBordRepository:
    def __init__(self, fabrique_connexion: Callable[[], sqlite3.Connection] = connecter):
        self._connecter = fabrique_connexion

    def _lire(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        cx = self._connecter()
        try:
            return cx.execute(sql, params).fetchall()
        finally:
            cx.close()

    def compter(self, table: str) -> int:
        if table not in _TABLES_COMPTABLES:
            raise ValueError(f"Table non autorisée : {table}")
        return self._lire(f"SELECT COUNT(*) FROM {table}")[0][0]

    def compter_presences(self) -> tuple[int, int]:
        """(présents, absents) sur l'ensemble des présences enregistrées.

        Écrit avec CASE WHEN (portable SQLite/Postgres) : SUM(statut = 'present') fonctionne
        sous SQLite (booléen = entier) mais pas sous Postgres (SUM() refuse le type boolean).
        """
        ligne = self._lire(
            "SELECT COALESCE(SUM(CASE WHEN statut = 'present' THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN statut = 'absent' THEN 1 ELSE 0 END), 0) FROM presence"
        )[0]
        return ligne[0], ligne[1]

    def cours_en_cours(self, jour: str, heure: str) -> list[sqlite3.Row]:
        """Séances du jour dont l'horaire contient l'heure donnée (début inclus, fin exclue)."""
        return self._lire(
            """SELECT m.nom AS matiere, t.valeur AS type, sa.nom AS salle, s.heure_debut, s.heure_fin,
                      e.prenom AS prenom_ens, e.nom AS nom_ens, n.nom AS niveau, sp.nom AS specialite
               FROM seance s
               JOIN matiere m ON m.id = s.matiere_id JOIN type_seance t ON t.id = s.type_id
               JOIN salle sa ON sa.id = s.salle_id JOIN enseignant e ON e.id = s.enseignant_id
               JOIN liste l ON l.id = s.liste_id JOIN niveau n ON n.id = l.niveau_id JOIN specialite sp ON sp.id = l.specialite_id
               WHERE s.jour = ? AND s.heure_debut <= ? AND s.heure_fin > ?
               ORDER BY s.heure_debut, sa.nom""", (jour, heure, heure))

    def toutes_les_salles(self) -> list[str]:
        return [r[0] for r in self._lire("SELECT nom FROM salle ORDER BY nom")]

    def salles_occupees(self, jour: str, heure: str) -> set[str]:
        return {r[0] for r in self._lire(
            """SELECT DISTINCT sa.nom FROM seance s JOIN salle sa ON sa.id = s.salle_id
               WHERE s.jour = ? AND s.heure_debut <= ? AND s.heure_fin > ?""", (jour, heure, heure))}

    def activite_recente(self, limite: int = 10) -> list[sqlite3.Row]:
        """Dernières présences saisies, des plus récentes aux plus anciennes."""
        return self._lire(
            """SELECT e.prenom, e.nom, p.statut, m.nom AS matiere, r.date_saisie
               FROM presence p JOIN rapport r ON r.id = p.rapport_id
               JOIN etudiant e ON e.id = p.etudiant_id JOIN matiere m ON m.id = r.matiere_id
               ORDER BY r.date_saisie DESC, r.id DESC, e.nom, e.prenom LIMIT ?""", (limite,))

    def etudiants_par_classe(self) -> list[tuple[str, str, int]]:
        """(niveau, spécialité, effectif), du plus grand effectif au plus petit.

        GROUP BY doit contenir chaque colonne non agrégée (exigence de Postgres, que SQLite ne vérifie pas).
        """
        return [tuple(r) for r in self._lire(
            """SELECT n.nom, sp.nom, COUNT(*) FROM etudiant e
               JOIN niveau n ON n.id = e.niveau_id JOIN specialite sp ON sp.id = e.specialite_id
               GROUP BY n.id, n.nom, sp.id, sp.nom ORDER BY COUNT(*) DESC, n.nom, sp.nom""")]

    def seances_par_jour(self) -> dict[str, int]:
        return {r[0]: r[1] for r in self._lire("SELECT jour, COUNT(*) FROM seance GROUP BY jour")}

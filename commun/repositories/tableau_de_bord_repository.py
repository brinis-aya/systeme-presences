"""Requêtes de lecture du tableau de bord (aucune écriture)."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter

_ACTIF = "JOIN utilisateur u USING(idpersonne) WHERE u.statut = 'ACTIF'"
_COMPTAGES = {"etudiant": f"etudiant {_ACTIF}", "enseignant": f"enseignant {_ACTIF}", "liste": "liste", "seance": "seance", "salle": "salle"}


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
        if table not in _COMPTAGES:
            raise ValueError(f"Table non autorisée : {table}")
        return self._lire(f"SELECT COUNT(*) FROM {_COMPTAGES[table]}")[0][0]

    def compter_presences(self) -> tuple[int, int]:
        """(présents, absents) sur l'ensemble des présences ; en retard et sortie non badgée comptent comme présents."""
        ligne = self._lire("SELECT COALESCE(SUM(statut <> 'ABSENT'), 0), COALESCE(SUM(statut = 'ABSENT'), 0) FROM presence")[0]
        return ligne[0], ligne[1]

    def cours_en_cours(self, date: str, heure: str) -> list[sqlite3.Row]:
        """Séances de la date dont l'horaire contient l'heure 'HH:MM' donnée (début inclus, fin exclue)."""
        return self._lire(
            """SELECT m.nom AS matiere, s.type, sa.nom AS salle, substr(s.heuredebut, 1, 5) AS heure_debut, substr(s.heurefin, 1, 5) AS heure_fin,
                      p.prenom AS prenom_ens, p.nom AS nom_ens, COALESCE(n.libelle, '') AS niveau, COALESCE(sp.libelle, '') AS specialite
               FROM seance s JOIN matiere m USING(idmatiere) JOIN salle sa USING(idsalle) JOIN personne p ON p.idpersonne = s.idenseignant
               LEFT JOIN liste l ON l.idliste = (SELECT MIN(idliste) FROM seanceliste sl WHERE sl.idseance = s.idseance)
               LEFT JOIN niveau n USING(idniveau) LEFT JOIN specialite sp USING(idspecialite)
               WHERE s.date = ? AND substr(s.heuredebut, 1, 5) <= ? AND substr(s.heurefin, 1, 5) > ?
               ORDER BY s.heuredebut, sa.nom""", (date, heure, heure))

    def toutes_les_salles(self) -> list[str]:
        return [r[0] for r in self._lire("SELECT nom FROM salle ORDER BY nom")]

    def salles_occupees(self, date: str, heure: str) -> set[str]:
        return {r["salle"] for r in self.cours_en_cours(date, heure)}

    def activite_recente(self, limite: int = 10) -> list[sqlite3.Row]:
        """Dernières présences enregistrées, des plus récentes aux plus anciennes (absents : à la fin de la séance)."""
        return self._lire(
            """SELECT p.prenom, p.nom, CASE pr.statut WHEN 'ABSENT' THEN 'absent' ELSE 'present' END AS statut, m.nom AS matiere,
                      COALESCE(pr.heureentree, s.date || ' ' || s.heurefin) AS date_saisie
               FROM presence pr JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere) JOIN personne p ON p.idpersonne = pr.idetudiant
               ORDER BY date_saisie DESC, pr.idpresence DESC LIMIT ?""", (limite,))

    def etudiants_par_classe(self) -> list[tuple[str, str, int]]:
        """(niveau, spécialité, effectif), du plus grand effectif au plus petit ; un étudiant de deux groupes compte une fois."""
        return [tuple(r) for r in self._lire(
            """SELECT v.niveau, v.specialite, COUNT(DISTINCT v.idetudiant) AS n FROM vueetudiant v JOIN utilisateur u ON u.idpersonne = v.idetudiant
               WHERE u.statut = 'ACTIF' GROUP BY v.niveau, v.specialite ORDER BY n DESC, v.niveau, v.specialite""")]

    def seances_par_jour(self) -> dict[str, int]:
        jours = ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi")          # strftime('%w')
        return {jours[int(r[0])]: r[1] for r in self._lire("SELECT strftime('%w', date), COUNT(*) FROM seance GROUP BY 1")}

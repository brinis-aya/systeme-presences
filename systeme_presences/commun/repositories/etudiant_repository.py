"""Accès SQL à la table etudiant (seul endroit où ce SQL est écrit). Requêtes portables SQLite et Postgres."""
from __future__ import annotations

from typing import Callable

from commun.database.connexion import connecter
from commun.models.etudiant import Etudiant


class EtudiantRepository:
    def __init__(self, fabrique_connexion: Callable = connecter):
        self._connecter = fabrique_connexion

    def lister(self) -> list[Etudiant]:
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """SELECT e.id, e.matricule, e.nom, e.prenom, e.niveau_id, n.nom, e.specialite_id, sp.nom
                   FROM etudiant e
                   JOIN niveau n ON n.id = e.niveau_id
                   JOIN specialite sp ON sp.id = e.specialite_id""").fetchall()
            return [Etudiant(l[0], l[1], l[2], l[3], l[4], l[5], l[6], l[7]) for l in lignes]
        finally:
            cx.close()

    def ajouter(self, matricule: str, nom: str, prenom: str, niveau_id: int, specialite_id: int) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("INSERT INTO etudiant (matricule, nom, prenom, niveau_id, specialite_id) VALUES (?, ?, ?, ?, ?)",
                           (matricule, nom, prenom, niveau_id, specialite_id))
        finally:
            cx.close()

    def modifier(self, id_etudiant: int, matricule: str, nom: str, prenom: str, niveau_id: int, specialite_id: int) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("UPDATE etudiant SET matricule = ?, nom = ?, prenom = ?, niveau_id = ?, specialite_id = ? WHERE id = ?",
                           (matricule, nom, prenom, niveau_id, specialite_id, id_etudiant))
        finally:
            cx.close()

    def supprimer(self, id_etudiant: int) -> None:
        cx = self._connecter()
        try:
            with cx:
                cx.execute("DELETE FROM etudiant WHERE id = ?", (id_etudiant,))
        finally:
            cx.close()

    def compter_dependances(self, id_etudiant: int) -> tuple[int, int]:
        """(nombre de listes, nombre de présences) qui disparaîtront avec l'étudiant (ON DELETE CASCADE)."""
        cx = self._connecter()
        try:
            listes = cx.execute("SELECT COUNT(*) FROM liste_etudiant WHERE etudiant_id = ?", (id_etudiant,)).fetchone()[0]
            presences = cx.execute("SELECT COUNT(*) FROM presence WHERE etudiant_id = ?", (id_etudiant,)).fetchone()[0]
            return int(listes), int(presences)
        finally:
            cx.close()

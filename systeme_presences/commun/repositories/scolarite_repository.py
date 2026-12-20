"""Accès SQL : enseignants, listes et appartenances, séances, rapports et présences.

Seul endroit où ce SQL est écrit. Requêtes portables SQLite et Postgres : chaque colonne non agrégée figure
dans le GROUP BY, pas de booléen dans SUM(), pas de fonction propre à un moteur.
"""
from __future__ import annotations

from typing import Callable

from commun.database.connexion import connecter
from commun.models.referentiel import Element
from commun.models.scolarite import (
    Enseignant, LignePresence, ListeEtudiants, RapportResume, Seance, StatistiqueEtudiant,
)


def _executer(fabrique: Callable, sql: str, params: tuple = ()) -> None:
    cx = fabrique()
    try:
        with cx:
            cx.execute(sql, params)
    finally:
        cx.close()


def _lignes(fabrique: Callable, sql: str, params: tuple = ()) -> list:
    cx = fabrique()
    try:
        return cx.execute(sql, params).fetchall()
    finally:
        cx.close()


class EnseignantRepository:
    def __init__(self, fabrique_connexion: Callable = connecter):
        self._fab = fabrique_connexion

    def lister(self) -> list[Enseignant]:
        return [Enseignant(l[0], l[1], l[2], l[3], l[4]) for l in _lignes(
            self._fab, "SELECT id, nom, prenom, email, username FROM enseignant")]

    def ajouter(self, nom: str, prenom: str, email: str, username: str, mot_de_passe_hache: str) -> None:
        _executer(self._fab, "INSERT INTO enseignant (nom, prenom, email, username, mot_de_passe) VALUES (?, ?, ?, ?, ?)",
                  (nom, prenom, email, username, mot_de_passe_hache))

    def modifier(self, id_enseignant: int, nom: str, prenom: str, email: str, username: str,
                 mot_de_passe_hache: str | None = None) -> None:
        if mot_de_passe_hache is None:                     # mot de passe inchangé
            _executer(self._fab, "UPDATE enseignant SET nom = ?, prenom = ?, email = ?, username = ? WHERE id = ?",
                      (nom, prenom, email, username, id_enseignant))
        else:
            _executer(self._fab,
                      "UPDATE enseignant SET nom = ?, prenom = ?, email = ?, username = ?, mot_de_passe = ? WHERE id = ?",
                      (nom, prenom, email, username, mot_de_passe_hache, id_enseignant))

    def supprimer(self, id_enseignant: int) -> None:
        _executer(self._fab, "DELETE FROM enseignant WHERE id = ?", (id_enseignant,))

    def compter_seances(self, id_enseignant: int) -> int:
        return int(_lignes(self._fab, "SELECT COUNT(*) FROM seance WHERE enseignant_id = ?", (id_enseignant,))[0][0])


class ListeRepository:
    def __init__(self, fabrique_connexion: Callable = connecter):
        self._fab = fabrique_connexion

    def lister(self) -> list[ListeEtudiants]:
        return [ListeEtudiants(l[0], l[1], l[2], l[3], l[4], l[5], int(l[6])) for l in _lignes(self._fab,
            """SELECT l.id, l.nom, l.niveau_id, n.nom, l.specialite_id, sp.nom,
                      (SELECT COUNT(*) FROM liste_etudiant ll WHERE ll.liste_id = l.id)
               FROM liste l
               JOIN niveau n ON n.id = l.niveau_id
               JOIN specialite sp ON sp.id = l.specialite_id""")]

    def ajouter(self, nom: str, niveau_id: int, specialite_id: int) -> None:
        _executer(self._fab, "INSERT INTO liste (nom, niveau_id, specialite_id) VALUES (?, ?, ?)",
                  (nom, niveau_id, specialite_id))

    def modifier(self, id_liste: int, nom: str, niveau_id: int, specialite_id: int) -> None:
        _executer(self._fab, "UPDATE liste SET nom = ?, niveau_id = ?, specialite_id = ? WHERE id = ?",
                  (nom, niveau_id, specialite_id, id_liste))

    def supprimer(self, id_liste: int) -> None:
        _executer(self._fab, "DELETE FROM liste WHERE id = ?", (id_liste,))

    def membres_ids(self, id_liste: int) -> set[int]:
        return {int(l[0]) for l in _lignes(self._fab, "SELECT etudiant_id FROM liste_etudiant WHERE liste_id = ?",
                                           (id_liste,))}

    def ajouter_membre(self, id_liste: int, id_etudiant: int) -> None:
        _executer(self._fab, "INSERT INTO liste_etudiant (liste_id, etudiant_id) VALUES (?, ?)", (id_liste, id_etudiant))

    def retirer_membre(self, id_liste: int, id_etudiant: int) -> None:
        _executer(self._fab, "DELETE FROM liste_etudiant WHERE liste_id = ? AND etudiant_id = ?", (id_liste, id_etudiant))


class SeanceRepository:
    def __init__(self, fabrique_connexion: Callable = connecter):
        self._fab = fabrique_connexion

    def lister(self) -> list[Seance]:
        return [Seance(l[0], l[1], l[2], l[3], l[4], f"{l[5]} {l[6]}", l[7], l[8], l[9], l[10], l[11], l[12], l[13], l[14])
                for l in _lignes(self._fab,
            """SELECT s.id, s.jour, s.heure_debut, s.heure_fin, s.enseignant_id, e.prenom, e.nom,
                      s.matiere_id, m.nom, s.salle_id, sa.nom, s.type_id, t.valeur, s.liste_id, l.nom
               FROM seance s
               JOIN enseignant e ON e.id = s.enseignant_id
               JOIN matiere m ON m.id = s.matiere_id
               JOIN salle sa ON sa.id = s.salle_id
               JOIN type_seance t ON t.id = s.type_id
               JOIN liste l ON l.id = s.liste_id""")]

    def ajouter(self, jour: str, heure_debut: str, heure_fin: str, enseignant_id: int, matiere_id: int,
                salle_id: int, type_id: int, liste_id: int) -> None:
        _executer(self._fab,
                  "INSERT INTO seance (jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id) "
                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                  (jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id))

    def modifier(self, id_seance: int, jour: str, heure_debut: str, heure_fin: str, enseignant_id: int,
                 matiere_id: int, salle_id: int, type_id: int, liste_id: int) -> None:
        _executer(self._fab,
                  "UPDATE seance SET jour = ?, heure_debut = ?, heure_fin = ?, enseignant_id = ?, matiere_id = ?, "
                  "salle_id = ?, type_id = ?, liste_id = ? WHERE id = ?",
                  (jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id, id_seance))

    def supprimer(self, id_seance: int) -> None:
        _executer(self._fab, "DELETE FROM seance WHERE id = ?", (id_seance,))

    def types(self) -> list[Element]:
        return [Element(l[0], l[1]) for l in _lignes(self._fab, "SELECT id, valeur FROM type_seance ORDER BY id")]


class RapportRepository:
    def __init__(self, fabrique_connexion: Callable = connecter):
        self._fab = fabrique_connexion

    @staticmethod
    def _filtres(matiere_id, liste_id, alias_rapport: str = "r") -> tuple[str, tuple]:
        conditions, params = [], []
        if matiere_id is not None:
            conditions.append(f"{alias_rapport}.matiere_id = ?")
            params.append(matiere_id)
        if liste_id is not None:
            conditions.append(f"{alias_rapport}.liste_id = ?")
            params.append(liste_id)
        return (" WHERE " + " AND ".join(conditions)) if conditions else "", tuple(params)

    def lister(self, matiere_id: int | None = None, liste_id: int | None = None) -> list[RapportResume]:
        where, params = self._filtres(matiere_id, liste_id)
        sql = f"""SELECT r.id, r.code, r.nom, r.date_saisie, r.statut, r.matiere_id, m.nom, r.liste_id, l.nom,
                         (SELECT COUNT(*) FROM presence p WHERE p.rapport_id = r.id AND p.statut = 'present'),
                         (SELECT COUNT(*) FROM presence p WHERE p.rapport_id = r.id AND p.statut = 'absent')
                  FROM rapport r
                  JOIN matiere m ON m.id = r.matiere_id
                  JOIN liste l ON l.id = r.liste_id{where}
                  ORDER BY r.date_saisie DESC, r.id DESC"""
        return [RapportResume(l[0], l[1], l[2], l[3], l[4], l[5], l[6], l[7], l[8], int(l[9]), int(l[10]))
                for l in _lignes(self._fab, sql, params)]

    def detail(self, id_rapport: int) -> list[LignePresence]:
        return [LignePresence(l[0], l[1], l[2], l[3], l[4]) for l in _lignes(self._fab,
            """SELECT e.id, e.matricule, e.nom, e.prenom, p.statut
               FROM presence p JOIN etudiant e ON e.id = p.etudiant_id
               WHERE p.rapport_id = ?
               ORDER BY e.nom, e.prenom""", (id_rapport,))]

    def statistiques(self, matiere_id: int | None = None, liste_id: int | None = None) -> list[StatistiqueEtudiant]:
        where, params = self._filtres(matiere_id, liste_id)
        sql = f"""SELECT e.id, e.matricule, e.nom, e.prenom,
                         SUM(CASE WHEN p.statut = 'present' THEN 1 ELSE 0 END), COUNT(*)
                  FROM presence p
                  JOIN rapport r ON r.id = p.rapport_id
                  JOIN etudiant e ON e.id = p.etudiant_id{where}
                  GROUP BY e.id, e.matricule, e.nom, e.prenom
                  ORDER BY e.nom, e.prenom"""
        return [StatistiqueEtudiant(l[0], l[1], l[2], l[3], int(l[4]), int(l[5]))
                for l in _lignes(self._fab, sql, params)]

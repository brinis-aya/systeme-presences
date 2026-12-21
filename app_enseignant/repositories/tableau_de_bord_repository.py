"""Requêtes SQL de lecture du tableau de bord Enseignant."""
from __future__ import annotations

import sqlite3
from typing import Callable

from commun.database.connexion import connecter

JOURS = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]


class TableauDeBordRepository:
    def __init__(self, fabrique_connexion: Callable[[], sqlite3.Connection] = connecter):
        self._connecter = fabrique_connexion

    def statistiques_generales(self, id_enseignant: int) -> dict:
        """Retourne les statistiques générales de l'enseignant connecté."""
        cx = self._connecter()
        try:
            ligne = cx.execute(
                """
                SELECT
                    (
                        SELECT COUNT(DISTINCT le.etudiant_id)
                        FROM seance s
                        JOIN liste_etudiant le ON le.liste_id = s.liste_id
                        WHERE s.enseignant_id = ?
                    ) AS nombre_etudiants,

                    COUNT(DISTINCT r.id) AS nombre_rapports,

                    COUNT(p.etudiant_id) AS nombre_enregistrements,

                    COALESCE(SUM(p.statut = 'present'), 0) AS nombre_presents,

                    COALESCE(SUM(p.statut = 'absent'), 0) AS nombre_absents

                FROM seance s
                JOIN rapport r ON r.seance_id = s.id
                LEFT JOIN presence p ON p.rapport_id = r.id
                WHERE s.enseignant_id = ?
                """,
                (id_enseignant, id_enseignant),
            ).fetchone()

            nombre_enregistrements = ligne["nombre_enregistrements"]
            nombre_presents = ligne["nombre_presents"]

            taux_presence = (
                round(nombre_presents / nombre_enregistrements * 100, 2)
                if nombre_enregistrements > 0
                else 0
            )

            return {
                "nombre_etudiants": ligne["nombre_etudiants"],
                "nombre_rapports": ligne["nombre_rapports"],
                "nombre_presents": nombre_presents,
                "nombre_absents": ligne["nombre_absents"],
                "taux_presence": taux_presence,
            }

        finally:
            cx.close()

    def etudiants_plus_absents(self, id_enseignant: int, limite: int = 10) -> list[dict]:
        """Classe les étudiants selon leur nombre d'absences."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT
                    e.id,
                    e.matricule,
                    e.nom,
                    e.prenom,
                    COUNT(CASE WHEN p.statut = 'absent' THEN 1 END) AS nombre_absences,
                    COUNT(p.statut) AS nombre_seances,
                    ROUND(
                        100.0 * COUNT(CASE WHEN p.statut = 'absent' THEN 1 END)
                        / NULLIF(COUNT(p.statut), 0),
                        2
                    ) AS taux_absence
                FROM seance s
                JOIN rapport r ON r.seance_id = s.id
                JOIN presence p ON p.rapport_id = r.id
                JOIN etudiant e ON e.id = p.etudiant_id
                WHERE s.enseignant_id = ?
                GROUP BY e.id, e.matricule, e.nom, e.prenom
                HAVING nombre_absences > 0
                ORDER BY nombre_absences DESC, taux_absence DESC
                LIMIT ?
                """,
                (id_enseignant, limite),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def presences_par_matiere(self, id_enseignant: int) -> list[dict]:
        """Calcule les statistiques de présence pour chaque matière."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT
                    m.id AS matiere_id,
                    m.nom AS matiere,
                    COUNT(CASE WHEN p.statut = 'present' THEN 1 END) AS nombre_presents,
                    COUNT(CASE WHEN p.statut = 'absent' THEN 1 END) AS nombre_absents,
                    COUNT(p.statut) AS total_enregistrements,
                    ROUND(
                        100.0 * COUNT(CASE WHEN p.statut = 'present' THEN 1 END)
                        / NULLIF(COUNT(p.statut), 0),
                        2
                    ) AS taux_presence
                FROM seance s
                JOIN rapport r ON r.seance_id = s.id
                JOIN matiere m ON m.id = s.matiere_id
                JOIN presence p ON p.rapport_id = r.id
                WHERE s.enseignant_id = ?
                GROUP BY m.id, m.nom
                ORDER BY taux_presence DESC, m.nom
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def evolution_presences(self, id_enseignant: int) -> list[dict]:
        """Calcule l'évolution mensuelle du taux de présence."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT
                    strftime('%Y-%m', r.date_saisie) AS mois,
                    COUNT(CASE WHEN p.statut = 'present' THEN 1 END) AS nombre_presents,
                    COUNT(CASE WHEN p.statut = 'absent' THEN 1 END) AS nombre_absents,
                    COUNT(p.statut) AS total_enregistrements,
                    ROUND(
                        100.0 * COUNT(CASE WHEN p.statut = 'present' THEN 1 END)
                        / NULLIF(COUNT(p.statut), 0),
                        2
                    ) AS taux_presence
                FROM seance s
                JOIN rapport r ON r.seance_id = s.id
                JOIN presence p ON p.rapport_id = r.id
                WHERE s.enseignant_id = ?
                GROUP BY strftime('%Y-%m', r.date_saisie)
                ORDER BY mois
                """,
                (id_enseignant,),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def alertes_absences(self, id_enseignant: int, seuil_absences: int = 3) -> list[dict]:
        """Étudiants dont le nombre d'absences atteint le seuil."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT
                    e.id,
                    e.matricule,
                    e.nom,
                    e.prenom,
                    COUNT(CASE WHEN p.statut = 'absent' THEN 1 END) AS nombre_absences,
                    COUNT(p.statut) AS nombre_seances
                FROM seance s
                JOIN rapport r ON r.seance_id = s.id
                JOIN presence p ON p.rapport_id = r.id
                JOIN etudiant e ON e.id = p.etudiant_id
                WHERE s.enseignant_id = ?
                GROUP BY e.id, e.matricule, e.nom, e.prenom
                HAVING nombre_absences >= ?
                ORDER BY nombre_absences DESC, e.nom, e.prenom
                """,
                (id_enseignant, seuil_absences),
            ).fetchall()

            return [dict(ligne) for ligne in lignes]

        finally:
            cx.close()

    def prochaines_seances(
        self, id_enseignant: int, jour: str, heure: str, limite: int = 5
    ) -> list[dict]:
        """Prochaines séances de l'enseignant à partir du jour et de l'heure donnés
        (ex. 'Lundi', '14:30')."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT
                    s.id,
                    s.jour,
                    s.heure_debut,
                    s.heure_fin,
                    m.nom AS matiere,
                    t.valeur AS type,
                    sa.nom AS salle,
                    l.nom AS liste
                FROM seance s
                JOIN matiere m ON m.id = s.matiere_id
                JOIN type_seance t ON t.id = s.type_id
                JOIN salle sa ON sa.id = s.salle_id
                JOIN liste l ON l.id = s.liste_id
                WHERE s.enseignant_id = ?
                """,
                (id_enseignant,),
            ).fetchall()
        finally:
            cx.close()

        index_aujourdhui = JOURS.index(jour)

        def decalage(ligne) -> int:
            d = (JOURS.index(ligne["jour"]) - index_aujourdhui) % 7
            # une séance déjà terminée aujourd'hui passe à la semaine suivante
            if d == 0 and ligne["heure_fin"] <= heure:
                d = 7
            return d

        classees = sorted(lignes, key=lambda l: (decalage(l), l["heure_debut"]))
        return [dict(l) for l in classees[:limite]]
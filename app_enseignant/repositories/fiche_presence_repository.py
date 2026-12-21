"""Requêtes SQL de la fiche de présence : historique d'une séance, modification journalisée."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Callable

from commun.database.connexion import connecter

STATUTS = ("present", "retard", "absent")
JOURS_SEMAINE = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")

# Séances « jumelles » d'une séance (1 paramètre : son id) : même enseignant, même liste, même matière,
# même type. Un cours qui a plusieurs créneaux dans la semaine n'a qu'UNE liste de présence.
JUMELLES = ("(SELECT s2.id FROM seance s1 JOIN seance s2 ON s2.liste_id = s1.liste_id "
            "AND s2.matiere_id = s1.matiere_id AND s2.type_id = s1.type_id "
            "AND s2.enseignant_id = s1.enseignant_id WHERE s1.id = ?)")


class FichePresenceRepository:

    def __init__(
        self,
        fabrique_connexion: Callable[[], sqlite3.Connection] = connecter,
        horloge: Callable[[], datetime] = datetime.now,
    ):
        self._connecter = fabrique_connexion
        self._horloge = horloge

    # ---------- lecture -----------------------------------------------------------------
    def obtenir_seance(self, id_seance: int, id_enseignant: int) -> dict | None:
        """Séance de l'enseignant, ou None si elle n'existe pas ou n'est pas la sienne."""
        cx = self._connecter()
        try:
            ligne = cx.execute(
                """
                SELECT s.id, s.jour, s.heure_debut, s.heure_fin, m.nom AS matiere, sa.nom AS salle,
                       ts.valeur AS type_seance, l.nom AS groupe, s.liste_id, s.matiere_id
                FROM seance s
                JOIN matiere m ON m.id = s.matiere_id
                JOIN salle sa ON sa.id = s.salle_id
                JOIN type_seance ts ON ts.id = s.type_id
                JOIN liste l ON l.id = s.liste_id
                WHERE s.id = ? AND s.enseignant_id = ?
                """,
                (id_seance, id_enseignant),
            ).fetchone()
            return dict(ligne) if ligne else None
        finally:
            cx.close()

    def obtenir_creneaux(self, id_seance: int) -> list[dict]:
        """Créneaux de la semaine qui partagent la fiche de cette séance (jumelles, dont elle-même)."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                "SELECT s.id, s.jour, s.heure_debut, s.heure_fin, sa.nom AS salle "
                "FROM seance s JOIN salle sa ON sa.id = s.salle_id "
                "WHERE s.id IN " + JUMELLES + " "
                "ORDER BY CASE s.jour WHEN 'Dimanche' THEN 1 WHEN 'Lundi' THEN 2 WHEN 'Mardi' THEN 3 "
                "WHEN 'Mercredi' THEN 4 WHEN 'Jeudi' THEN 5 WHEN 'Vendredi' THEN 6 WHEN 'Samedi' THEN 7 "
                "ELSE 8 END, s.heure_debut, s.id",
                (id_seance,),
            ).fetchall()
            return [dict(l) for l in lignes]
        finally:
            cx.close()

    def obtenir_colonnes(self, id_seance: int) -> list[dict]:
        """Dates où la liste a eu cours (un rapport par date, tous créneaux confondus), de la plus ancienne à la plus récente."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT id AS rapport_id, date(date_saisie) AS date
                FROM rapport WHERE seance_id IN {JUMELLES}
                ORDER BY date_saisie, id
                """.replace("{JUMELLES}", JUMELLES),
                (id_seance,),
            ).fetchall()
            return [dict(l) for l in lignes]
        finally:
            cx.close()

    def obtenir_etudiants(self, id_seance: int) -> list[dict]:
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT e.id AS etudiant_id, e.matricule, e.nom, e.prenom
                FROM seance s
                JOIN liste_etudiant le ON le.liste_id = s.liste_id
                JOIN etudiant e ON e.id = le.etudiant_id
                WHERE s.id = ?
                ORDER BY e.nom, e.prenom, e.id
                """,
                (id_seance,),
            ).fetchall()
            return [dict(l) for l in lignes]
        finally:
            cx.close()

    def obtenir_presences(self, id_seance: int) -> list[dict]:
        """Toutes les lignes de présence des rapports de la séance (avec les détails éventuels)."""
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """
                SELECT p.rapport_id, p.etudiant_id, p.statut,
                       d.minutes_retard, d.source
                FROM rapport r
                JOIN presence p ON p.rapport_id = r.id
                LEFT JOIN presence_detail d
                       ON d.rapport_id = p.rapport_id AND d.etudiant_id = p.etudiant_id
                WHERE r.seance_id IN {JUMELLES}
                """.replace("{JUMELLES}", JUMELLES),
                (id_seance,),
            ).fetchall()
            return [dict(l) for l in lignes]
        finally:
            cx.close()

    def obtenir_journal(self, id_seance: int, id_etudiant: int | None = None) -> list[dict]:
        """Modifications manuelles des présences de la séance, de la plus récente à la plus ancienne."""
        cx = self._connecter()
        try:
            sql = """
                SELECT j.id, j.rapport_id, date(r.date_saisie) AS date_seance, j.etudiant_id,
                       e.matricule, e.nom, e.prenom,
                       TRIM(COALESCE(en.prenom, '') || ' ' || COALESCE(en.nom, '')) AS enseignant,
                       j.ancien_statut, j.ancien_minutes, j.nouveau_statut, j.nouveau_minutes,
                       j.motif, j.date_modification
                FROM presence_journal j
                JOIN rapport r ON r.id = j.rapport_id
                JOIN etudiant e ON e.id = j.etudiant_id
                LEFT JOIN enseignant en ON en.id = j.enseignant_id
                WHERE r.seance_id IN {JUMELLES}
            """.replace("{JUMELLES}", JUMELLES)
            params: list = [id_seance]
            if id_etudiant is not None:
                sql += " AND j.etudiant_id = ?"
                params.append(id_etudiant)
            sql += " ORDER BY j.date_modification DESC, j.id DESC"
            lignes = cx.execute(sql, params).fetchall()
            return [dict(l) | {"enseignant": l["enseignant"] or None} for l in lignes]
        finally:
            cx.close()

    # ---------- écriture ----------------------------------------------------------------
    def creer_rapport_du_jour(self, id_seance: int, id_enseignant: int) -> int:
        """Crée (ou retrouve) le rapport d'aujourd'hui pour la séance ; retourne son id.

        Sert à la saisie manuelle quand personne n'a badgé : aucune ligne de présence n'est créée,
        les étudiants apparaissent donc absents tant que l'enseignant ne les corrige pas.
        """
        cx = self._connecter()
        try:
            cx.execute("BEGIN IMMEDIATE")
            try:
                seance = self._seance_de(cx, id_seance, id_enseignant)
                maintenant = self._horloge().strftime("%Y-%m-%d %H:%M:%S")
                existant = cx.execute(
                    "SELECT id FROM rapport WHERE seance_id IN " + JUMELLES + " AND date(date_saisie) = ?",
                    (id_seance, maintenant[:10]),
                ).fetchone()
                if existant:
                    cx.execute("COMMIT")
                    return existant["id"]
                curseur = cx.execute(
                    "INSERT INTO rapport(nom, date_saisie, statut, seance_id, matiere_id, liste_id) "
                    "VALUES (?, ?, 'SAISI_SEMAINE', ?, ?, ?)",
                    (f"Rapport du {maintenant[:10]}", maintenant, self._creneau_du_jour(cx, id_seance),
                     seance["matiere_id"], seance["liste_id"]),
                )
                cx.execute("COMMIT")
                return curseur.lastrowid
            except Exception:
                cx.execute("ROLLBACK")
                raise
        finally:
            cx.close()

    def modifier_presence(
        self,
        id_seance: int,
        id_rapport: int,
        id_etudiant: int,
        statut: str,
        minutes_retard: int | None,
        id_enseignant: int,
        motif: str | None = None,
    ) -> bool:
        """Modifie une présence et l'enregistre dans le journal. Retourne False si rien ne change."""
        cx = self._connecter()
        try:
            cx.execute("BEGIN IMMEDIATE")
            try:
                self._seance_de(cx, id_seance, id_enseignant)
                if not cx.execute("SELECT 1 FROM rapport WHERE id = ? AND seance_id IN " + JUMELLES,
                                  (id_rapport, id_seance)).fetchone():
                    raise ValueError("Cette date n'appartient pas à la séance.")
                if not cx.execute(
                    "SELECT 1 FROM seance s JOIN liste_etudiant le ON le.liste_id = s.liste_id "
                    "WHERE s.id = ? AND le.etudiant_id = ?", (id_seance, id_etudiant)).fetchone():
                    raise ValueError("Étudiant non associé à cette séance.")

                ancien = cx.execute(
                    """
                    SELECT p.statut, d.minutes_retard
                    FROM presence p
                    LEFT JOIN presence_detail d
                           ON d.rapport_id = p.rapport_id AND d.etudiant_id = p.etudiant_id
                    WHERE p.rapport_id = ? AND p.etudiant_id = ?
                    """,
                    (id_rapport, id_etudiant),
                ).fetchone()
                ancien_statut = ancien["statut"] if ancien else "absent"   # ce que l'enseignant voyait
                ancien_minutes = ancien["minutes_retard"] if ancien else None
                if ancien_statut == statut and ancien_minutes == minutes_retard:
                    cx.execute("ROLLBACK")
                    return False

                cx.execute(
                    "INSERT INTO presence(rapport_id, etudiant_id, statut) VALUES (?, ?, ?) "
                    "ON CONFLICT(rapport_id, etudiant_id) DO UPDATE SET statut = excluded.statut",
                    (id_rapport, id_etudiant, statut),
                )
                cx.execute(
                    "INSERT INTO presence_detail(rapport_id, etudiant_id, minutes_retard, source) "
                    "VALUES (?, ?, ?, 'manuel') "
                    "ON CONFLICT(rapport_id, etudiant_id) DO UPDATE "
                    "SET minutes_retard = excluded.minutes_retard, source = 'manuel'",
                    (id_rapport, id_etudiant, minutes_retard),
                )
                cx.execute(
                    "INSERT INTO presence_journal(rapport_id, etudiant_id, enseignant_id, ancien_statut, "
                    "ancien_minutes, nouveau_statut, nouveau_minutes, motif, date_modification) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (id_rapport, id_etudiant, id_enseignant, ancien_statut, ancien_minutes, statut,
                     minutes_retard, motif, self._horloge().strftime("%Y-%m-%d %H:%M:%S")),
                )
                cx.execute("COMMIT")
                return True
            except Exception:
                if cx.in_transaction:
                    cx.execute("ROLLBACK")
                raise
        finally:
            cx.close()

    def _creneau_du_jour(self, cx: sqlite3.Connection, id_seance: int) -> int:
        """Créneau auquel rattacher le rapport d'aujourd'hui : celui du jour de la semaine, sinon la séance ouverte."""
        jour = JOURS_SEMAINE[self._horloge().weekday()]
        ligne = cx.execute(
            "SELECT id FROM seance WHERE id IN " + JUMELLES + " AND jour = ? ORDER BY heure_debut, id LIMIT 1",
            (id_seance, jour),
        ).fetchone()
        return ligne["id"] if ligne else id_seance

    @staticmethod
    def _seance_de(cx: sqlite3.Connection, id_seance: int, id_enseignant: int) -> sqlite3.Row:
        seance = cx.execute(
            "SELECT matiere_id, liste_id FROM seance WHERE id = ? AND enseignant_id = ?",
            (id_seance, id_enseignant),
        ).fetchone()
        if seance is None:
            raise ValueError("Séance introuvable pour cet enseignant.")
        return seance
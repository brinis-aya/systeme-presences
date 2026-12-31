"""Lectures de l'accueil et des notifications de l'enseignant (lecture seule)."""
from __future__ import annotations

from datetime import date, timedelta

from commun.database.connexion import connecter

PRESENT = "('PRESENT','EN_RETARD','SORTIE_NON_BADGEE')"


class AccueilRepository:
    def __init__(self, fabrique_connexion=connecter):
        self._connecter = fabrique_connexion

    def _lire(self, sql: str, parametres: tuple) -> list[dict]:
        cx = self._connecter()
        try:
            return [dict(l) for l in cx.execute(sql, parametres).fetchall()]
        finally:
            cx.close()

    def indicateurs(self, enseignant: int, jour: date) -> dict:
        return self._lire(
            f"""SELECT
                 (SELECT COUNT(*) FROM seance WHERE idenseignant = ? AND substr(date, 1, 7) = ?) AS seances_mois,
                 (SELECT COUNT(*) FROM presence p JOIN seance s USING(idseance)
                   WHERE s.idenseignant = ? AND s.date = ? AND p.statut IN {PRESENT}) AS presents_jour""",
            (enseignant, jour.isoformat()[:7], enseignant, jour.isoformat()))[0]

    def seances_du(self, enseignant: int, jour: date) -> list[dict]:
        """Séances du jour ; à défaut, celles du prochain jour qui en comporte."""
        return self._lire(
            """SELECT s.date, substr(s.heuredebut, 1, 5) AS debut, substr(s.heurefin, 1, 5) AS fin,
                      m.nom AS matiere, sa.nom AS salle,
                      (SELECT group_concat(l.nom, ', ') FROM seanceliste sl JOIN liste l USING(idliste)
                        WHERE sl.idseance = s.idseance) AS groupe
               FROM seance s JOIN matiere m USING(idmatiere) JOIN salle sa USING(idsalle)
               WHERE s.idenseignant = ? AND s.date =
                     (SELECT MIN(date) FROM seance WHERE idenseignant = ? AND date >= ?)
               ORDER BY s.heuredebut""", (enseignant, enseignant, jour.isoformat()))

    def repartition(self, enseignant: int, depuis: str) -> dict:
        """Présents, en retard et absents depuis une date (chaîne vide : depuis le début)."""
        return self._lire(
            """SELECT COALESCE(SUM(p.statut IN ('PRESENT','SORTIE_NON_BADGEE')), 0) AS presents,
                      COALESCE(SUM(p.statut = 'EN_RETARD'), 0) AS retards,
                      COALESCE(SUM(p.statut = 'ABSENT'), 0) AS absents
               FROM presence p JOIN seance s USING(idseance) WHERE s.idenseignant = ? AND s.date >= ?""",
            (enseignant, depuis))[0]

    def tendance(self, enseignant: int, jour: date) -> list[tuple[date, int | None]]:
        """Taux de présence de chacun des 7 derniers jours (None : aucune présence ce jour)."""
        debut = jour - timedelta(days=6)
        lignes = self._lire(
            f"""SELECT s.date, SUM(p.statut IN {PRESENT}) AS presents, COUNT(*) AS total
                FROM presence p JOIN seance s USING(idseance)
                WHERE s.idenseignant = ? AND s.date BETWEEN ? AND ? GROUP BY s.date""",
            (enseignant, debut.isoformat(), jour.isoformat()))
        taux = {l["date"]: round(100 * l["presents"] / l["total"]) for l in lignes}
        return [(j, taux.get(j.isoformat())) for j in (debut + timedelta(days=i) for i in range(7))]

    def activite(self, enseignant: int, limite: int = 3) -> list[dict]:
        """Actions réellement enregistrées : corrections, présences saisies et actions du compte."""
        return self._lire(
            """SELECT * FROM (
                 SELECT 'correction' AS genre, c.dateheure AS quand,
                        'Correction de présence : ' || m.nom || ' du ' || strftime('%d/%m/%Y', s.date) AS texte
                 FROM correction c JOIN presence p USING(idpresence) JOIN seance s USING(idseance)
                 JOIN matiere m USING(idmatiere) WHERE c.idenseignant = ?
                 UNION ALL
                 SELECT 'presence', s.date || ' ' || s.heuredebut,
                        'Présences enregistrées : ' || m.nom || ' du ' || strftime('%d/%m/%Y', s.date)
                 FROM seance s JOIN matiere m USING(idmatiere)
                 WHERE s.idenseignant = ? AND EXISTS (SELECT 1 FROM presence p WHERE p.idseance = s.idseance)
                 UNION ALL
                 SELECT 'action', dateheure, action || COALESCE(' : ' || detail, '')
                 FROM historiqueaction WHERE idutilisateur = ?)
               ORDER BY quand DESC LIMIT ?""", (enseignant, enseignant, enseignant, limite))

    def notifications(self, enseignant: int) -> list[dict]:
        """Notifications liées aux séances de l'enseignant."""
        return self._lire(
            """SELECT n.contenu, n.dateenvoi, n.type, n.statut, s.date, m.nom AS matiere, sa.nom AS salle
               FROM notification n JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere)
               JOIN salle sa USING(idsalle) WHERE s.idenseignant = ? ORDER BY n.dateenvoi DESC""", (enseignant,))

    def nb_notifications(self, enseignant: int) -> int:
        return self._lire("""SELECT COUNT(*) AS n FROM notification n JOIN seance s USING(idseance)
                             WHERE s.idenseignant = ? AND n.statut IS NOT 'TRAITEE'""", (enseignant,))[0]["n"]

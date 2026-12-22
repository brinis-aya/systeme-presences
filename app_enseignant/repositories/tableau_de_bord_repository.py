"""Lectures du tableau de bord sur le schéma de référence."""
from datetime import date, datetime

from commun.database.connexion import connecter

JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")


class TableauDeBordRepository:
    def __init__(self, fabrique_connexion=connecter):
        self._connecter = fabrique_connexion

    def _lire(self, sql, parametres):
        cx = self._connecter()
        try:
            return [dict(l) for l in cx.execute(sql, parametres).fetchall()]
        finally:
            cx.close()

    def statistiques_generales(self, id_enseignant):
        return self._lire(
            """
            SELECT
              (SELECT COUNT(DISTINCT a.idetudiant)
               FROM seance s JOIN seanceliste sl ON sl.idseance = s.idseance
               JOIN appartenance a ON a.idliste = sl.idliste
               WHERE s.idenseignant = ?) AS nombre_etudiants,
              COUNT(DISTINCT p.idseance) AS nombre_rapports,
              COUNT(CASE WHEN p.statut IN ('PRESENT','EN_RETARD','SORTIE_NON_BAGGEE') THEN 1 END)
                AS nombre_presents,
              COUNT(CASE WHEN p.statut = 'ABSENT' THEN 1 END) AS nombre_absents,
              COUNT(p.idpresence) AS total
            FROM seance s LEFT JOIN presence p ON p.idseance = s.idseance
            WHERE s.idenseignant = ?
            """, (id_enseignant, id_enseignant),
        )[0]

    def etudiants_plus_absents(self, id_enseignant, limite=10):
        return self._absences(id_enseignant, 1, limite, inclure_taux=True)

    def alertes_absences(self, id_enseignant, seuil_absences=3):
        return self._absences(id_enseignant, seuil_absences, None, inclure_taux=False)

    def _absences(self, id_enseignant, seuil, limite, inclure_taux):
        lignes = self._lire(
            """
            SELECT e.idpersonne AS id, e.matricule, pe.nom, pe.prenom,
                   COUNT(CASE WHEN p.statut = 'ABSENT' THEN 1 END) AS nombre_absences,
                   COUNT(p.idpresence) AS nombre_seances
            FROM seance s JOIN presence p ON p.idseance = s.idseance
            JOIN etudiant e ON e.idpersonne = p.idetudiant
            JOIN personne pe ON pe.idpersonne = e.idpersonne
            WHERE s.idenseignant = ?
            GROUP BY e.idpersonne, e.matricule, pe.nom, pe.prenom
            HAVING COUNT(CASE WHEN p.statut = 'ABSENT' THEN 1 END) >= ?
            """, (id_enseignant, seuil),
        )
        for ligne in lignes:
            ligne["taux_absence"] = round(100 * ligne["nombre_absences"] / ligne["nombre_seances"], 2)
        lignes.sort(key=lambda l: (-l["nombre_absences"], -l["taux_absence"], l["nom"], l["prenom"]))
        return lignes if limite is None else lignes[:max(0, limite)]

    def presences_par_matiere(self, id_enseignant):
        return self._lire(
            """
            SELECT m.idmatiere AS matiere_id, m.nom AS matiere,
                   COUNT(CASE WHEN p.statut IN ('PRESENT','EN_RETARD','SORTIE_NON_BAGGEE') THEN 1 END)
                     AS nombre_presents,
                   COUNT(CASE WHEN p.statut = 'ABSENT' THEN 1 END) AS nombre_absents,
                   COUNT(p.idpresence) AS total_enregistrements,
                   ROUND(100.0 * COUNT(CASE WHEN p.statut IN
                     ('PRESENT','EN_RETARD','SORTIE_NON_BAGGEE') THEN 1 END)
                     / COUNT(p.idpresence), 2) AS taux_presence
            FROM seance s JOIN matiere m ON m.idmatiere = s.idmatiere
            JOIN presence p ON p.idseance = s.idseance
            WHERE s.idenseignant = ?
            GROUP BY m.idmatiere, m.nom ORDER BY taux_presence DESC, m.nom
            """, (id_enseignant,),
        )

    def evolution_presences(self, id_enseignant):
        return self._lire(
            """
            SELECT substr(s.date, 1, 7) AS mois,
                   COUNT(CASE WHEN p.statut IN ('PRESENT','EN_RETARD','SORTIE_NON_BAGGEE') THEN 1 END)
                     AS nombre_presents,
                   COUNT(CASE WHEN p.statut = 'ABSENT' THEN 1 END) AS nombre_absents,
                   COUNT(p.idpresence) AS total_enregistrements,
                   ROUND(100.0 * COUNT(CASE WHEN p.statut IN
                     ('PRESENT','EN_RETARD','SORTIE_NON_BAGGEE') THEN 1 END)
                     / COUNT(p.idpresence), 2) AS taux_presence
            FROM seance s JOIN presence p ON p.idseance = s.idseance
            WHERE s.idenseignant = ?
            GROUP BY substr(s.date, 1, 7) ORDER BY mois
            """, (id_enseignant,),
        )

    def prochaines_seances(self, id_enseignant, jour, heure, limite=5, date_reference=None):
        # date_reference permet de tester le calendrier à une date déterminée.
        reference = date_reference or date.today()
        if isinstance(reference, str):
            reference = date.fromisoformat(reference)
        instant = datetime.fromisoformat(f"{reference.isoformat()} {heure}")
        lignes = self._lire(
            """
            SELECT s.idseance AS id, s.date, s.heuredebut AS heure_debut,
                   s.heurefin AS heure_fin, m.nom AS matiere, s.type,
                   sa.nom AS salle,
                   (SELECT group_concat(l.nom, ', ') FROM seanceliste sl
                    JOIN liste l ON l.idliste = sl.idliste
                    WHERE sl.idseance = s.idseance) AS liste
            FROM seance s JOIN matiere m ON m.idmatiere = s.idmatiere
            JOIN salle sa ON sa.idsalle = s.idsalle
            WHERE s.idenseignant = ? AND s.etat NOT IN ('TERMINEE', 'ENSEIGNANT_ABSENT')
              AND datetime(s.date || ' ' || s.heurefin) > datetime(?)
            ORDER BY s.date, s.heuredebut, s.idseance LIMIT ?
            """, (id_enseignant, instant.isoformat(sep=" "), max(0, limite)),
        )
        for ligne in lignes:
            ligne["jour"] = JOURS[date.fromisoformat(ligne["date"]).weekday()]
            ligne["liste"] = ligne["liste"] or "Aucun groupe"
        return lignes

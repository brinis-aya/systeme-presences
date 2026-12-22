"""Fiches de présence du schéma de référence, une séance par date."""

from datetime import datetime
import sqlite3

from commun.database.connexion import connecter

JOURS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
VERS_INTERFACE = {
    "PRESENT": "present",
    "EN_RETARD": "retard",
    "ABSENT": "absent",
    "SORTIE_NON_BAGGEE": "sortie_non_badgee",
}
VERS_BASE = {"present": "PRESENT", "retard": "EN_RETARD", "absent": "ABSENT"}


class FichePresenceRepository:
    def __init__(self, fabrique_connexion=connecter, horloge=datetime.now):
        self._connecter = fabrique_connexion
        self._horloge = horloge

    @staticmethod
    def _seance_de(cx, id_seance, id_enseignant):
        ligne = cx.execute(
            """
            SELECT s.idseance AS id, s.date, s.heuredebut AS heure_debut,
                   s.heurefin AS heure_fin, m.nom AS matiere, sa.nom AS salle,
                   s.type AS type_seance, s.idmatiere AS matiere_id
            FROM seance s
            JOIN matiere m ON m.idmatiere = s.idmatiere
            JOIN salle sa ON sa.idsalle = s.idsalle
            WHERE s.idseance = ? AND s.idenseignant = ?
            """, (id_seance, id_enseignant),
        ).fetchone()
        if ligne is None:
            raise ValueError("Séance introuvable pour cet enseignant.")
        return ligne

    def obtenir_seance(self, id_seance, id_enseignant):
        cx = self._connecter()
        try:
            try:
                ligne = self._seance_de(cx, id_seance, id_enseignant)
            except ValueError:
                return None
            groupes = cx.execute(
                """SELECT l.idliste, l.nom FROM seanceliste sl
                   JOIN liste l ON l.idliste = sl.idliste
                   WHERE sl.idseance = ? ORDER BY l.nom, l.idliste""",
                (id_seance,),
            ).fetchall()
            s = dict(ligne)
            s["jour"] = JOURS[datetime.fromisoformat(s.pop("date")).weekday()]
            s["groupe"] = ", ".join(g["nom"] for g in groupes)
            # Champ historique du modèle d'affichage. Les requêtes utilisent toutes les listes.
            s["liste_id"] = groupes[0]["idliste"] if groupes else 0
            return s
        finally:
            cx.close()

    def obtenir_creneaux(self, id_seance):
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """SELECT s.idseance AS id, s.date, s.heuredebut AS heure_debut,
                          s.heurefin AS heure_fin, sa.nom AS salle
                   FROM seance s JOIN salle sa ON sa.idsalle = s.idsalle
                   WHERE s.idseance = ?""", (id_seance,),
            ).fetchall()
            resultat = []
            for ligne in lignes:
                c = dict(ligne)
                c["jour"] = JOURS[datetime.fromisoformat(c.pop("date")).weekday()]
                resultat.append(c)
            return resultat
        finally:
            cx.close()

    def obtenir_colonnes(self, id_seance):
        cx = self._connecter()
        try:
            return [dict(l) for l in cx.execute(
                "SELECT idseance AS rapport_id, date FROM seance WHERE idseance = ?",
                (id_seance,),
            )]
        finally:
            cx.close()

    def obtenir_etudiants(self, id_seance):
        cx = self._connecter()
        try:
            return [dict(l) for l in cx.execute(
                """SELECT DISTINCT e.idpersonne AS etudiant_id, e.matricule, p.nom, p.prenom
                   FROM seanceliste sl
                   JOIN appartenance a ON a.idliste = sl.idliste
                   JOIN etudiant e ON e.idpersonne = a.idetudiant
                   JOIN personne p ON p.idpersonne = e.idpersonne
                   WHERE sl.idseance = ? ORDER BY p.nom, p.prenom, e.idpersonne""",
                (id_seance,),
            )]
        finally:
            cx.close()

    def obtenir_presences(self, id_seance):
        cx = self._connecter()
        try:
            lignes = cx.execute(
                """SELECT p.idseance AS rapport_id, p.idetudiant AS etudiant_id,
                          p.statut, p.heureentree, s.date, s.heuredebut,
                          EXISTS(SELECT 1 FROM correction c
                                 WHERE c.idpresence = p.idpresence) AS manuel,
                          (SELECT c.nouveauminutes FROM correction c
                           WHERE c.idpresence = p.idpresence
                           ORDER BY c.dateheure DESC, c.idcorrection DESC LIMIT 1) AS minutes
                   FROM presence p JOIN seance s ON s.idseance = p.idseance
                   WHERE p.idseance = ?""", (id_seance,),
            ).fetchall()
            resultat = []
            for l in lignes:
                minutes = l["minutes"]
                if l["statut"] == "EN_RETARD" and minutes is None and l["heureentree"]:
                    try:
                        debut = datetime.fromisoformat(l["date"] + " " + l["heuredebut"])
                        ecart = datetime.fromisoformat(l["heureentree"]) - debut
                        minutes = max(0, int(ecart.total_seconds() // 60))
                    except ValueError:
                        minutes = None
                resultat.append({
                    "rapport_id": l["rapport_id"], "etudiant_id": l["etudiant_id"],
                    "statut": VERS_INTERFACE[l["statut"]],
                    "minutes_retard": minutes if l["statut"] == "EN_RETARD" else None,
                    "source": "manuel" if l["manuel"] else "badge",
                })
            return resultat
        finally:
            cx.close()

    def obtenir_journal(self, id_seance, id_etudiant=None):
        cx = self._connecter()
        try:
            sql = """
                SELECT c.idcorrection AS id, pr.idseance AS rapport_id,
                       s.date AS date_seance, pr.idetudiant AS etudiant_id,
                       e.matricule, p.nom, p.prenom,
                       en.prenom || ' ' || en.nom AS enseignant,
                       c.ancienstatut, c.ancienminutes, c.nouveaustatut, c.nouveauminutes,
                       c.motif, c.dateheure AS date_modification
                FROM correction c JOIN presence pr ON pr.idpresence = c.idpresence
                JOIN seance s ON s.idseance = pr.idseance
                JOIN etudiant e ON e.idpersonne = pr.idetudiant
                JOIN personne p ON p.idpersonne = e.idpersonne
                JOIN personne en ON en.idpersonne = c.idenseignant
                WHERE pr.idseance = ?
            """
            params = [id_seance]
            if id_etudiant is not None:
                sql += " AND pr.idetudiant = ?"
                params.append(id_etudiant)
            sql += " ORDER BY c.dateheure DESC, c.idcorrection DESC"
            resultat = []
            for ligne in cx.execute(sql, params):
                d = dict(ligne)
                d["ancien_statut"] = VERS_INTERFACE[d.pop("ancienstatut")]
                d["nouveau_statut"] = VERS_INTERFACE[d.pop("nouveaustatut")]
                d["ancien_minutes"] = d.pop("ancienminutes")
                d["nouveau_minutes"] = d.pop("nouveauminutes")
                resultat.append(d)
            return resultat
        finally:
            cx.close()

    def creer_rapport_du_jour(self, id_seance, id_enseignant):
        # L'interface historique utilise rapport_id. Ici cet identifiant est celui de la séance.
        cx = self._connecter()
        try:
            self._seance_de(cx, id_seance, id_enseignant)
            return id_seance
        finally:
            cx.close()

    def modifier_presence(self, id_seance, id_rapport, id_etudiant, statut,
                          minutes_retard, id_enseignant, motif=None):
        if statut not in VERS_BASE:
            raise ValueError("Statut de correction invalide.")
        if not motif or not motif.strip():
            raise ValueError("Le motif est obligatoire.")
        if statut == "retard":
            if type(minutes_retard) is not int or not 1 <= minutes_retard <= 600:
                raise ValueError("Indiquer un retard entre 1 et 600 minutes.")
        else:
            minutes_retard = None
        cx = self._connecter()
        try:
            with cx:
                cx.execute("BEGIN IMMEDIATE")
                self._seance_de(cx, id_seance, id_enseignant)
                if id_rapport != id_seance:
                    raise ValueError("Séance invalide.")
                membre = cx.execute(
                    """SELECT 1 FROM seanceliste sl JOIN appartenance a
                       ON a.idliste = sl.idliste WHERE sl.idseance = ? AND a.idetudiant = ?""",
                    (id_seance, id_etudiant),
                ).fetchone()
                if not membre:
                    raise ValueError("Étudiant absent des groupes de cette séance.")
                ancien = cx.execute(
                    """SELECT idpresence, statut FROM presence
                       WHERE idseance = ? AND idetudiant = ?""",
                    (id_seance, id_etudiant),
                ).fetchone()
                ancien_statut = ancien["statut"] if ancien else "ABSENT"
                ancien_minutes = None
                if ancien and ancien_statut == "EN_RETARD":
                    for p in self.obtenir_presences_dans_connexion(cx, id_seance):
                        if p["etudiant_id"] == id_etudiant:
                            ancien_minutes = p["minutes_retard"]
                            break
                nouveau = VERS_BASE[statut]
                if ancien_statut == nouveau and ancien_minutes == minutes_retard:
                    return False
                if ancien:
                    id_presence = ancien["idpresence"]
                    cx.execute("UPDATE presence SET statut = ? WHERE idpresence = ?",
                               (nouveau, id_presence))
                else:
                    id_presence = cx.execute(
                        "INSERT INTO presence(idseance, idetudiant, statut) VALUES (?, ?, ?)",
                        (id_seance, id_etudiant, nouveau),
                    ).lastrowid
                cx.execute(
                    """INSERT INTO correction(dateheure, ancienstatut, nouveaustatut, motif,
                       idpresence, idenseignant, ancienminutes, nouveauminutes)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (self._horloge().strftime("%Y-%m-%d %H:%M:%S"), ancien_statut, nouveau,
                     motif.strip(), id_presence, id_enseignant, ancien_minutes, minutes_retard),
                )
            return True
        finally:
            cx.close()

    @staticmethod
    def obtenir_presences_dans_connexion(cx, id_seance):
        lignes = cx.execute(
            """SELECT p.idetudiant AS etudiant_id, p.heureentree, s.date, s.heuredebut,
                      (SELECT c.nouveauminutes FROM correction c
                       WHERE c.idpresence = p.idpresence
                       ORDER BY c.dateheure DESC, c.idcorrection DESC LIMIT 1) AS minutes
               FROM presence p JOIN seance s ON s.idseance = p.idseance
               WHERE p.idseance = ? AND p.statut = 'EN_RETARD'""", (id_seance,),
        ).fetchall()
        resultat = []
        for l in lignes:
            minutes = l["minutes"]
            if minutes is None and l["heureentree"]:
                try:
                    debut = datetime.fromisoformat(l["date"] + " " + l["heuredebut"])
                    minutes = max(0, int((datetime.fromisoformat(l["heureentree"]) - debut).total_seconds() // 60))
                except ValueError:
                    pass
            resultat.append({"etudiant_id": l["etudiant_id"], "minutes_retard": minutes})
        return resultat

"""SQL du suivi et contrôle, adapté au schéma commun. Mêmes méthodes et mêmes colonnes que la version d'origine."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

CONDITIONS_NOTIFICATIONS = {
    "toutes": "1 = 1",
    "non_traitees": "n.statut IS NOT 'TRAITEE'",
    "traitees": "n.statut = 'TRAITEE'",
    "enseignant_absent": "n.type = 'ENSEIGNANT_ABSENT'",
    "pv_absence_collective": "n.type = 'ABSENCE_COLLECTIVE'",
}
_TYPES = "CASE n.type WHEN 'ENSEIGNANT_ABSENT' THEN 'enseignant_absent' WHEN 'ABSENCE_COLLECTIVE' THEN 'pv_absence_collective' ELSE n.type END"
_GROUPES = "(SELECT group_concat(l.nom, ', ') FROM seanceliste sl JOIN liste l USING(idliste) WHERE sl.idseance = s.idseance)"


class SuiviRepository(Depot):
    def notifications(self, filtre: str = "toutes") -> list[sqlite3.Row]:
        condition = CONDITIONS_NOTIFICATIONS.get(filtre, "1 = 1")
        return self._lire(
            f"""SELECT n.idnotification AS id, n.dateenvoi AS horodatage, {_TYPES} AS type, s.date AS date_seance,
                       n.contenu AS message, (n.statut IS 'TRAITEE') AS lue,
                       m.nom AS matiere, sa.nom AS salle, p.prenom || ' ' || p.nom AS enseignant
                FROM notification n JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere)
                JOIN salle sa USING(idsalle) JOIN personne p ON p.idpersonne = s.idenseignant
                WHERE {condition} ORDER BY n.dateenvoi DESC, n.idnotification DESC""")

    def nb_non_traitees(self) -> int:
        return self._un("SELECT COUNT(*) FROM notification WHERE statut IS NOT 'TRAITEE'")[0]

    def traiter(self, acteur: CompteResponsable, id_: int) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE notification SET statut = 'TRAITEE' WHERE idnotification = ?", (id_,))
            tracer(cx, acteur, "traitement", "notification", f"Notification #{id_} marquée comme traitée")

    def traiter_toutes(self, acteur: CompteResponsable) -> int:
        with self._transaction() as cx:
            nb = cx.execute("UPDATE notification SET statut = 'TRAITEE' WHERE statut IS NOT 'TRAITEE'").rowcount
            tracer(cx, acteur, "traitement groupé", "notifications", f"{nb} notification(s) traitée(s)")
        return nb

    def pv(self, du: str = "", au: str = "", groupe: str = "") -> list[sqlite3.Row]:
        return self._lire(
            f"""SELECT * FROM (
                  SELECT v.idpv AS id, v.datecreation AS horodatage, s.date AS date_seance, m.nom AS seance,
                         p.prenom || ' ' || p.nom AS enseignant, {_GROUPES} AS groupe, sa.nom AS salle,
                         (SELECT MIN(t.dateheure) FROM tentativeacces t JOIN badge b USING(idbadge)
                           WHERE t.idseance = s.idseance AND t.decision = 'AUTORISE'
                             AND b.idpersonne = s.idenseignant) AS enseignant_arrive_le,
                         (SELECT COUNT(DISTINCT a.idetudiant) FROM seanceliste sl JOIN appartenance a USING(idliste)
                           JOIN utilisateur u ON u.idpersonne = a.idetudiant
                           WHERE sl.idseance = s.idseance AND u.statut = 'ACTIF') AS effectif
                  FROM procesverbal v JOIN seance s USING(idseance) JOIN matiere m USING(idmatiere)
                  JOIN salle sa USING(idsalle) JOIN personne p ON p.idpersonne = s.idenseignant)
                WHERE (? = '' OR date_seance >= ?) AND (? = '' OR date_seance <= ?) AND (? = '' OR groupe LIKE ?)
                ORDER BY horodatage DESC, id DESC""", (du, du, au, au, groupe, f"%{groupe}%"))

    def corrections(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT horodatage, auteur, seance, date_seance, etudiant, ancien_statut, nouveau_statut, motif FROM (
                  SELECT c.idcorrection AS id, c.dateheure AS horodatage, pe.prenom || ' ' || pe.nom AS auteur,
                         m.nom AS seance, s.date AS date_seance, pt.prenom || ' ' || pt.nom AS etudiant,
                         c.ancienstatut AS ancien_statut, c.nouveaustatut AS nouveau_statut, c.motif
                  FROM correction c JOIN presence pr USING(idpresence) JOIN seance s USING(idseance)
                  JOIN matiere m USING(idmatiere) JOIN personne pe ON pe.idpersonne = c.idenseignant
                  JOIN personne pt ON pt.idpersonne = pr.idetudiant)
               WHERE ? = '' OR auteur LIKE ? OR etudiant LIKE ? OR seance LIKE ? OR motif LIKE ?
               ORDER BY horodatage DESC, id DESC""", (texte, motif, motif, motif, motif))

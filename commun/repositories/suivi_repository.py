"""SQL du suivi et contrôle : notifications (traitement tracé), PV d'absence (lecture), corrections (lecture)."""
from __future__ import annotations

import sqlite3

from commun.models.compte import CompteResponsable
from commun.repositories.base import Depot
from commun.repositories.historique_repository import tracer

ROLE = "responsable"

# filtre demandé -> condition SQL fixe (jamais de texte saisi dans le SQL)
CONDITIONS_NOTIFICATIONS = {
    "toutes": "1 = 1",
    "non_traitees": "n.lue = 0",
    "traitees": "n.lue = 1",
    "enseignant_absent": "n.type = 'enseignant_absent'",
    "pv_absence_collective": "n.type = 'pv_absence_collective'",
}


class SuiviRepository(Depot):
    def notifications(self, filtre: str = "toutes") -> list[sqlite3.Row]:
        condition = CONDITIONS_NOTIFICATIONS.get(filtre, "1 = 1")
        return self._lire(
            f"""SELECT n.id, n.horodatage, n.type, n.date_seance, n.message, n.lue,
                       m.nom AS matiere, sa.nom AS salle, e.prenom || ' ' || e.nom AS enseignant
                FROM notification n
                LEFT JOIN seance s ON s.id = n.seance_id LEFT JOIN matiere m ON m.id = s.matiere_id
                LEFT JOIN salle sa ON sa.id = s.salle_id LEFT JOIN enseignant e ON e.id = s.enseignant_id
                WHERE {condition} ORDER BY n.horodatage DESC, n.id DESC""")

    def nb_non_traitees(self) -> int:
        return self._un("SELECT COUNT(*) FROM notification WHERE lue = 0")[0]

    def traiter(self, acteur: CompteResponsable, id_: int) -> None:
        with self._transaction() as cx:
            cx.execute("UPDATE notification SET lue = 1 WHERE id = ?", (id_,))
            tracer(cx, acteur, "traitement", "notification", f"Notification #{id_} marquée comme traitée", role=ROLE)

    def traiter_toutes(self, acteur: CompteResponsable) -> int:
        with self._transaction() as cx:
            nb = cx.execute("UPDATE notification SET lue = 1 WHERE lue = 0").rowcount
            tracer(cx, acteur, "traitement groupé", "notifications", f"{nb} notification(s) traitée(s)", role=ROLE)
        return nb

    def pv(self, du: str = "", au: str = "", groupe: str = "") -> list[sqlite3.Row]:
        return self._lire(
            """SELECT id, horodatage, date_seance, seance, enseignant, groupe, salle, enseignant_arrive_le, effectif
               FROM pv_absence
               WHERE (? = '' OR date_seance >= ?) AND (? = '' OR date_seance <= ?) AND (? = '' OR groupe LIKE ?)
               ORDER BY horodatage DESC, id DESC""", (du, du, au, au, groupe, f"%{groupe}%"))

    def corrections(self, texte: str = "") -> list[sqlite3.Row]:
        motif = f"%{texte}%"
        return self._lire(
            """SELECT horodatage, auteur, seance, date_seance, etudiant, ancien_statut, nouveau_statut, motif
               FROM historique_correction
               WHERE ? = '' OR auteur LIKE ? OR etudiant LIKE ? OR seance LIKE ? OR motif LIKE ?
               ORDER BY horodatage DESC, id DESC""", (texte, motif, motif, motif, motif))

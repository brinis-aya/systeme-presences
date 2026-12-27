"""Suivi et contrôle : notifications (traitement tracé), procès-verbaux d'absence, historique des corrections."""
from __future__ import annotations

from commun.models.compte import CompteResponsable
from commun.repositories.suivi_repository import SuiviRepository

FILTRES_NOTIFICATIONS = (("toutes", "Toutes"), ("non_traitees", "Non traitées"), ("traitees", "Traitées"),
                         ("enseignant_absent", "Enseignants absents"), ("pv_absence_collective", "PV d'absence"))
LIBELLES_TYPE = {"enseignant_absent": "Enseignant absent", "pv_absence_collective": "PV d'absence collective"}


class SuiviService:
    def __init__(self, repo: SuiviRepository | None = None):
        self._repo = repo or SuiviRepository()

    def notifications(self, filtre: str = "toutes") -> list[dict]:
        return [{**dict(r), "type_libelle": LIBELLES_TYPE.get(r["type"], r["type"]),
                 "statut": "Traitée" if r["lue"] else "Non traitée"} for r in self._repo.notifications(filtre)]

    def nb_non_traitees(self) -> int:
        return self._repo.nb_non_traitees()

    def traiter(self, acteur: CompteResponsable, ligne: dict) -> str:
        self._repo.traiter(acteur, int(ligne["id"]))
        return "Notification marquée comme traitée."

    def tout_traiter(self, acteur: CompteResponsable) -> str:
        nb = self._repo.traiter_toutes(acteur)
        return f"{nb} notification(s) marquée(s) comme traitée(s)."

    def pv(self, du: str = "", au: str = "", groupe: str = "") -> list[dict]:
        return [{**dict(r), "numero": f"PV-{r['date_seance'][:4]}-{r['id']:03d}"}
                for r in self._repo.pv(du.strip(), au.strip(), groupe.strip())]

    def corrections(self, texte: str = "") -> list[dict]:
        return [dict(r) for r in self._repo.corrections(texte.strip())]

"""Consultations en lecture seule : journal des accès (UC29) et historiques (UC03, EF-33)."""
from __future__ import annotations

from commun.models.libelles import MOTIFS_REFUS, STATUTS
from commun.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from commun.repositories.historique_repository import HistoriqueRepository
from commun.repositories.journal_repository import JournalRepository
from app_admin.services.communs import lire_date, lire_periode

DECISIONS = {"AUTORISE": "Autorisé", "REFUSE": "Refusé"}
TYPES_PERSONNE = {"etudiant": "Étudiant", "enseignant": "Enseignant", "agent": "Agent", None: "—"}


class ConsultationService:
    def __init__(self, journal: JournalRepository | None = None, historique: HistoriqueRepository | None = None,
                 edt: EmploiDuTempsRepository | None = None):
        self._journal = journal or JournalRepository()
        self._historique = historique or HistoriqueRepository()
        self._edt = edt or EmploiDuTempsRepository()

    def salles_du_journal(self) -> list[tuple[str, str]]:
        return [(n, n) for n in self._journal.salles()]

    def enseignants(self) -> list[tuple[int, str]]:
        return [(r["id"], r["nom"]) for r in self._edt.choix("enseignant")]

    def journal(self, salle: str = "", du: str = "", au: str = "", personne: str = "", decision: str = "") -> list[dict]:
        du, au = lire_periode(du, au)
        return [dict(r) | {"decision": DECISIONS[r["decision"]], "type_personne": TYPES_PERSONNE[r["type_personne"]],
                           "motif": MOTIFS_REFUS.get(r["motif"], "")}
                for r in self._journal.lister(salle=salle, du=du, au=au, personne=personne.strip(), decision=decision)]

    def corrections(self, enseignant_id: str = "", seance: str = "", date_: str = "") -> list[dict]:
        return [dict(r) | {"ancien_statut": STATUTS[r["ancien_statut"]],
                           "nouveau_statut": STATUTS[r["nouveau_statut"]]}
                for r in self._historique.corrections(enseignant_id=int(enseignant_id) if enseignant_id else None,
                                                      seance=seance.strip(), date=lire_date(date_, "Date"))]

    def actions(self, texte: str = "", date_: str = "") -> list[dict]:
        return [dict(r) for r in self._historique.actions(date=lire_date(date_, "Date"), texte=texte.strip())]

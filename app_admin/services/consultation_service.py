"""Consultations en lecture seule : journal des accès (UC29) et historiques (UC03, EF-33)."""
from __future__ import annotations

import re
from datetime import date

from commun.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from commun.repositories.historique_repository import HistoriqueRepository
from commun.repositories.journal_repository import JournalRepository
from app_admin.services.communs import ErreurMetier

DECISIONS = {"autorise": "Autorisé", "refuse": "Refusé"}
TYPES_PERSONNE = {"etudiant": "Étudiant", "enseignant": "Enseignant", "agent": "Agent", None: "—"}
STATUTS = {"present": "Présent", "absent": "Absent", "retard": "En retard", "en_retard": "En retard", "sortie_non_badgee": "Sortie non badgée"}


def lire_date(texte: str, libelle: str) -> str:
    """'' ou une date AAAA-MM-JJ / JJ/MM/AAAA -> 'AAAA-MM-JJ'."""
    texte = (texte or "").strip()
    if not texte:
        return ""
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", texte) or re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", texte)
    try:
        if m is None:
            raise ValueError
        a, b, c = (int(x) for x in m.groups())
        return (date(a, b, c) if len(m.group(1)) == 4 else date(c, b, a)).isoformat()
    except ValueError:
        raise ErreurMetier(f"{libelle} invalide : utilisez le format JJ/MM/AAAA (ex. 05/01/2027).") from None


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
        du, au = lire_date(du, "Date de début"), lire_date(au, "Date de fin")
        if du and au and du > au:
            raise ErreurMetier("La date de début est après la date de fin : corrigez la période.")
        return [dict(r) | {"decision": DECISIONS[r["decision"]], "type_personne": TYPES_PERSONNE.get(r["type_personne"], r["type_personne"]),
                           "sens": "Entrée" if r["sens"] == "entree" else "Sortie"}
                for r in self._journal.lister(salle=salle, du=du, au=au, personne=personne.strip(), decision=decision)]

    def corrections(self, enseignant_id: str = "", seance: str = "", date_: str = "") -> list[dict]:
        return [dict(r) | {"ancien_statut": STATUTS.get(r["ancien_statut"], r["ancien_statut"]),
                           "nouveau_statut": STATUTS.get(r["nouveau_statut"], r["nouveau_statut"])}
                for r in self._historique.corrections(enseignant_id=int(enseignant_id) if enseignant_id else None,
                                                      seance=seance.strip(), date=lire_date(date_, "Date"))]

    def actions(self, texte: str = "", date_: str = "") -> list[dict]:
        return [dict(r) for r in self._historique.actions(date=lire_date(date_, "Date"), texte=texte.strip())]

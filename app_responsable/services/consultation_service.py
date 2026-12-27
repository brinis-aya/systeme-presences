"""Consultation en lecture seule : statistiques des étudiants, charge horaire des enseignants, occupation des salles."""
from __future__ import annotations

from datetime import timedelta

from app_responsable.services.tableau_de_bord_service import maintenant
from commun.repositories.consultation_repository import ConsultationRepository
from commun.repositories.tableau_de_bord_repository import TableauDeBordRepository
from commun.utils.taux import taux_presence

HEURES_REFERENCE_SALLE = 36     # base du taux d'occupation d'une salle (règle reprise de la version TypeScript)


def minutes(heure: str) -> int:
    h, m = heure.split(":")
    return int(h) * 60 + int(m)


def duree_heures(debut: str, fin: str) -> float:
    return (minutes(fin) - minutes(debut)) / 60


class ConsultationService:
    def __init__(self, consultation: ConsultationRepository | None = None,
                 tableau: TableauDeBordRepository | None = None):
        self._consultation = consultation or ConsultationRepository()
        self._tableau = tableau or TableauDeBordRepository()

    def _heures_semaine(self, cle: str) -> dict[int, float]:
        """Heures de la semaine en cours (dimanche à samedi), par enseignant ou par salle."""
        jour = maintenant().date()
        dimanche = jour - timedelta(days=(jour.weekday() + 1) % 7)
        heures: dict[int, float] = {}
        for s in self._consultation.horaires(dimanche.isoformat(), (dimanche + timedelta(days=6)).isoformat()):
            heures[s[cle]] = heures.get(s[cle], 0) + duree_heures(s["heure_debut"], s["heure_fin"])
        return heures

    def etudiants(self, texte: str = "") -> list[dict]:
        lignes = []
        for r in self._consultation.etudiants(texte):
            d = dict(r)
            taux = taux_presence(d["presents"], d["absents"])
            d["taux"] = "—" if taux is None else taux
            for champ in ("niveau", "specialite", "groupes"):
                d[champ] = d[champ] or "—"
            lignes.append(d)
        return lignes

    def historique_etudiant(self, etudiant_id: int) -> list[dict]:
        return [dict(r) for r in self._consultation.historique_etudiant(etudiant_id)]

    def enseignants(self, texte: str = "") -> list[dict]:
        heures = self._heures_semaine("idenseignant")
        return [{**dict(r), "heures": round(heures.get(r["id"], 0), 1)} for r in self._consultation.enseignants(texte)]

    def salles(self, texte: str = "") -> list[dict]:
        instant = maintenant()
        date, heure = instant.strftime("%Y-%m-%d"), instant.strftime("%H:%M")
        en_cours = {c["salle"]: c["matiere"] for c in self._tableau.cours_en_cours(date, heure)}
        heures = self._heures_semaine("idsalle")
        lignes = []
        for r in self._consultation.salles(texte):
            h = heures.get(r["id"], 0)
            lignes.append({
                "id": r["id"], "nom": r["nom"], "type": r["type"] or "Non renseigné", "seances": r["seances"],
                "heures": round(h, 1), "occupation": min(100, int(h * 100 / HEURES_REFERENCE_SALLE + 0.5)),
                "statut": "Occupée" if r["nom"] in en_cours else "Libre", "cours": en_cours.get(r["nom"], "—"),
            })
        return lignes

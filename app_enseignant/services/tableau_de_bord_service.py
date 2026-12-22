"""Calculs du tableau de bord Enseignant : toutes les données sont filtrées par l'enseignant connecté.

Règles : taux de présence = présents / (présents + absents), arrondi ; alerte = étudiant dont le nombre d'absences
atteint SEUIL_ALERTE_ABSENCES (valeur provisoire, à confirmer avec le cahier des charges) ; aucune donnée inventée.
"""
from __future__ import annotations

from datetime import datetime

from app_enseignant.models.tableau_de_bord import (
    DonneesTableauDeBordEnseignant, EtudiantAbsences, Repartition, SeanceAVenir, StatistiquesEnseignant,
)
from app_enseignant.repositories.tableau_de_bord_repository import TableauDeBordRepository

JOURS_PAR_RANG = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")   # datetime.weekday()
MOIS_ABREGES = ("Jan", "Fév", "Mar", "Avr", "Mai", "Jun", "Jul", "Aoû", "Sep", "Oct", "Nov", "Déc")
SEUIL_ALERTE_ABSENCES = 3
NB_MOIS_EVOLUTION = 6
LIMITE_ABSENTS = 5
LIMITE_SEANCES = 5


def maintenant() -> datetime:
    """Horloge unique du tableau de bord (remplaçable dans les tests)."""
    return datetime.now()


def jour_de(instant: datetime) -> str:
    return JOURS_PAR_RANG[instant.weekday()]


def _pourcent(valeur: float | None) -> int:
    return int((valeur or 0) + 0.5)


def _libelle_mois(mois: str) -> str:
    """'2026-12' -> 'Déc'."""
    try:
        return MOIS_ABREGES[int(mois.split("-")[1]) - 1]
    except (IndexError, ValueError):
        return mois


def _etudiant(l: dict) -> EtudiantAbsences:
    return EtudiantAbsences(
        nom_complet=f"{l['prenom']} {l['nom']}".strip() or "Inconnu", matricule=l["matricule"],
        absences=l["nombre_absences"], seances=l["nombre_seances"])


class TableauDeBordService:
    def __init__(self, repository: TableauDeBordRepository | None = None):
        self._repo = repository or TableauDeBordRepository()

    def charger(self, id_enseignant: int) -> DonneesTableauDeBordEnseignant:
        instant = maintenant()
        jour, heure = jour_de(instant), instant.strftime("%H:%M")

        s = self._repo.statistiques_generales(id_enseignant)
        stats = StatistiquesEnseignant(s["nombre_etudiants"], s["nombre_rapports"], s["nombre_presents"], s["nombre_absents"])

        absents = tuple(_etudiant(l) for l in self._repo.etudiants_plus_absents(id_enseignant, LIMITE_ABSENTS))
        matieres = tuple(Repartition(l["matiere"], _pourcent(l["taux_presence"]))
                         for l in self._repo.presences_par_matiere(id_enseignant))
        evolution = tuple(Repartition(_libelle_mois(l["mois"]), _pourcent(l["taux_presence"]))
                          for l in self._repo.evolution_presences(id_enseignant))[-NB_MOIS_EVOLUTION:]
        alertes = tuple(_etudiant(l) for l in self._repo.alertes_absences(id_enseignant, SEUIL_ALERTE_ABSENCES))
        seances = tuple(SeanceAVenir(
            jour=l["jour"], debut=l["heure_debut"], fin=l["heure_fin"], matiere=l["matiere"],
            type=l["type"] or "Cours", salle=l["salle"], classe=l["liste"],
        ) for l in self._repo.prochaines_seances(
    id_enseignant, jour, heure, LIMITE_SEANCES,
    date_reference=instant.date(),
))

        return DonneesTableauDeBordEnseignant(
            instant, jour, heure, stats, absents, matieres, evolution, alertes, SEUIL_ALERTE_ABSENCES, seances)
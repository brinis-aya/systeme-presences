"""Contrôleur du tableau de bord : charge les données et prépare les libellés d'affichage."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app_responsable.services.tableau_de_bord_service import TableauDeBordService
from commun.models.tableau_de_bord import DonneesTableauDeBord

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")

SEUIL_FAIBLE, SEUIL_MOYEN = 3, 6      # couleur de la carte « cours en cours » (UIComponentsFactory.getCourseColor)


@dataclass(frozen=True)
class ResultatChargement:
    donnees: DonneesTableauDeBord | None
    erreur: str | None = None


def date_en_francais(instant: datetime) -> str:
    """Ex. « vendredi 11 décembre 2026 » (équivalent de EEEE dd MMMM yyyy en locale française)."""
    return f"{JOURS[instant.weekday()]} {instant.day:02d} {MOIS[instant.month - 1]} {instant.year}"


def niveau_charge(nb_cours: int) -> str:
    """'aucun' (0), 'faible' (1-3), 'moyen' (4-6), 'eleve' (7+) : détermine la couleur de la carte."""
    if nb_cours == 0:
        return "aucun"
    if nb_cours <= SEUIL_FAIBLE:
        return "faible"
    return "moyen" if nb_cours <= SEUIL_MOYEN else "eleve"


class TableauDeBordController:
    def __init__(self, service: TableauDeBordService | None = None):
        self._service = service or TableauDeBordService()

    def charger(self) -> ResultatChargement:
        try:
            return ResultatChargement(self._service.charger())
        except Exception as e:                 # base absente, verrouillée, corrompue...
            return ResultatChargement(None, f"Erreur lors du chargement : {e}")

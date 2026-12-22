"""Contrôleur du tableau de bord Enseignant : charge les données de l'enseignant connecté."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app_enseignant.models.tableau_de_bord import DonneesTableauDeBordEnseignant
from app_enseignant.services.tableau_de_bord_service import TableauDeBordService

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")


@dataclass(frozen=True)
class ResultatChargement:
    donnees: DonneesTableauDeBordEnseignant | None
    erreur: str | None = None


def date_en_francais(instant: datetime) -> str:
    """Ex. « samedi 19 décembre 2026 »."""
    return f"{JOURS[instant.weekday()]} {instant.day:02d} {MOIS[instant.month - 1]} {instant.year}"


class TableauDeBordController:
    def __init__(self, id_enseignant: int, service: TableauDeBordService | None = None):
        self._id_enseignant = id_enseignant
        self._service = service or TableauDeBordService()

    def charger(self) -> ResultatChargement:
        try:
            return ResultatChargement(self._service.charger(self._id_enseignant))
        except Exception as e:                 # base absente, verrouillée, corrompue...
            return ResultatChargement(None, f"Erreur lors du chargement : {e}")
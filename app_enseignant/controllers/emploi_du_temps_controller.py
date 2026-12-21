"""Contrôleur de l'emploi du temps Enseignant."""

from app_enseignant.services.emploi_du_temps_service import (
    EmploiDuTempsService,
)


class EmploiDuTempsController:
    def __init__(self, id_enseignant: int, service=None):
        self.id_enseignant = id_enseignant
        self._service = service or EmploiDuTempsService()

    def charger_seances(self):
        """Charge les séances de l'enseignant connecté."""
        return self._service.obtenir_emploi_du_temps(
            self.id_enseignant
        )
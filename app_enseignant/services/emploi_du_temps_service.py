"""Service de gestion de l'emploi du temps Enseignant."""

from app_enseignant.models.emploi_du_temps import Seance
from app_enseignant.repositories.emploi_du_temps_repository import (
    EmploiDuTempsRepository,
)


class EmploiDuTempsService:
    def __init__(self, repository=None):
        self._repository = repository or EmploiDuTempsRepository()

    def obtenir_emploi_du_temps(self, id_enseignant: int) -> tuple[Seance, ...]:
        """Retourne les séances de l'enseignant sous forme d'objets."""

        donnees = self._repository.obtenir_seances(id_enseignant)

        return tuple(Seance(**seance) for seance in donnees)
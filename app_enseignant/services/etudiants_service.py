"""Service de consultation des étudiants."""

from app_enseignant.models.etudiants import Etudiant
from app_enseignant.repositories.etudiants_repository import (
    EtudiantsRepository,
)


class EtudiantsService:

    def __init__(self, repository=None):
        self._repository = repository or EtudiantsRepository()

    def obtenir_etudiants(self, id_enseignant: int) -> tuple[Etudiant, ...]:
        """Retourne les étudiants des groupes de l'enseignant."""

        donnees = self._repository.obtenir_etudiants(id_enseignant)

        return tuple(
            Etudiant(**etudiant)
            for etudiant in donnees
        )
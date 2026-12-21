"""Service de gestion de la saisie des présences."""

from app_enseignant.models.saisie_presence import (
    EtudiantPresence,
    SeancePresence,
)
from app_enseignant.repositories.saisie_presence_repository import (
    SaisiePresenceRepository,
)


class SaisiePresenceService:

    def __init__(self, repository=None):
        self._repository = repository or SaisiePresenceRepository()

    def obtenir_seances(self, id_enseignant: int) -> tuple[SeancePresence, ...]:
        """Retourne les séances de l'enseignant."""

        donnees = self._repository.obtenir_seances(id_enseignant)

        return tuple(SeancePresence(**seance) for seance in donnees)

    def obtenir_etudiants(self, id_seance: int) -> tuple[EtudiantPresence, ...]:
        """Retourne les étudiants associés à une séance."""

        donnees = self._repository.obtenir_etudiants(id_seance)

        return tuple(
            EtudiantPresence(**etudiant)
            for etudiant in donnees
        )

    def enregistrer_presences(self, id_seance: int, presences: list[dict]) -> int:
        """Enregistre les présences des étudiants d'une séance."""

        return self._repository.enregistrer_presences(
            id_seance,
            presences,
        )
"""Contrôleur de la saisie des présences."""

from app_enseignant.services.saisie_presence_service import (
    SaisiePresenceService,
)


class SaisiePresenceController:

    def __init__(self, id_enseignant: int, service=None):
        self.id_enseignant = id_enseignant
        self._service = service or SaisiePresenceService()

    def charger_seances(self):
        """Charge les séances de l'enseignant connecté."""
        return self._service.obtenir_seances(self.id_enseignant)

    def charger_etudiants(self, id_seance: int):
        """Charge les étudiants de la séance sélectionnée."""
        return self._service.obtenir_etudiants(id_seance)

    def enregistrer_presences(self, id_seance: int, presences: list[dict]):
        """Enregistre les présences de la séance sélectionnée."""

        return self._service.enregistrer_presences(
            id_seance,
            presences,
        )
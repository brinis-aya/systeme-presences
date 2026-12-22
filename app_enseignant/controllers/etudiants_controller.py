"""Contrôleur de consultation des étudiants."""

from app_enseignant.services.etudiants_service import EtudiantsService


class EtudiantsController:

    def __init__(self, id_enseignant: int, service=None):
        self.id_enseignant = id_enseignant
        self._service = service or EtudiantsService()

    def charger_etudiants(self):
        """Charge les étudiants des groupes de l'enseignant connecté."""

        return self._service.obtenir_etudiants(self.id_enseignant)
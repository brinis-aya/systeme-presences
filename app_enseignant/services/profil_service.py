"""Consultation du profil enseignant."""
from app_enseignant.repositories.profil_repository import ProfilRepository


class ProfilService:
    def __init__(self, repository=None):
        self._repository = repository or ProfilRepository()

    def obtenir_profil(self, id_enseignant):
        return self._repository.obtenir_profil(id_enseignant)

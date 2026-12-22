"""Service d'authentification des enseignants."""
from __future__ import annotations

from commun.repositories.enseignant_repository import EnseignantRepository
from commun.utils.securite import (
    doit_etre_rehache,
    hacher_mot_de_passe,
    verifier_mot_de_passe,
)


class AuthentificationService:
    def __init__(self, repository: EnseignantRepository | None = None):
        self._repo = repository or EnseignantRepository()

    def authentifier(self, username: str, mot_de_passe: str) -> dict | None:
        """Retourne les informations de l'enseignant si les identifiants sont corrects."""
        if not username or not mot_de_passe:
            return None

        ligne = self._repo.trouver_par_username(username)

        if ligne is None:
            return None

        if not verifier_mot_de_passe(mot_de_passe, ligne["mot_de_passe"]):
            return None

        if doit_etre_rehache(ligne["mot_de_passe"]):
            self._repo.mettre_a_jour_mot_de_passe(
                ligne["id"],
                hacher_mot_de_passe(mot_de_passe),
            )

        return {
            "id": ligne["id"],
            "username": ligne["username"],
            "nom": ligne["nom"],
            "prenom": ligne["prenom"],
            "email": ligne["email"],
        }
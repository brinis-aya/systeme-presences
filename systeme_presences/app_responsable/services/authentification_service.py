"""Authentification du Responsable.

Règle d'origine (AuthenticationService.java) : le couple identifiant / mot de passe doit
correspondre exactement à un compte Responsable. Seule différence technique : le mot de passe
est comparé à son hachage au lieu d'être stocké en clair.
"""
from __future__ import annotations

from commun.models.compte import CompteResponsable
from commun.repositories.responsable_repository import ResponsableRepository
from commun.utils.securite import doit_etre_rehache, hacher_mot_de_passe, verifier_mot_de_passe


class AuthentificationService:
    def __init__(self, repository: ResponsableRepository | None = None):
        self._repo = repository or ResponsableRepository()

    def authentifier(self, username: str, mot_de_passe: str) -> CompteResponsable | None:
        """Retourne le compte si les identifiants sont corrects, sinon None (sans dire lequel est faux)."""
        ligne = self._repo.trouver_par_username(username)
        if ligne is None or not verifier_mot_de_passe(mot_de_passe, ligne["mot_de_passe"]):
            return None
        if doit_etre_rehache(ligne["mot_de_passe"]):
            self._repo.mettre_a_jour_mot_de_passe(ligne["id"], hacher_mot_de_passe(mot_de_passe))
        return CompteResponsable(ligne["id"], ligne["username"], ligne["nom"], ligne["prenom"], ligne["email"])

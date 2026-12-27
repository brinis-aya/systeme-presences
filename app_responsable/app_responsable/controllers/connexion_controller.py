"""Contrôleur de l'écran de connexion : valide la saisie et traduit le résultat en message.

Messages et ordre des contrôles identiques à LoginView.java.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app_responsable.services.authentification_service import AuthentificationService
from commun.models.compte import CompteResponsable

MSG_CHAMPS_VIDES = "Veuillez remplir tous les champs"
MSG_REFUSE = "Nom d'utilisateur ou mot de passe incorrect"
MSG_ERREUR = "Erreur lors de l'authentification"
MSG_SUCCES = "Connexion réussie!"


class Statut(Enum):
    CHAMPS_VIDES = "champs_vides"
    REFUSE = "refuse"
    ERREUR = "erreur"
    SUCCES = "succes"


@dataclass(frozen=True)
class ResultatConnexion:
    statut: Statut
    message: str
    compte: CompteResponsable | None = None

    @property
    def reussi(self) -> bool:
        return self.statut is Statut.SUCCES


class ConnexionController:
    def __init__(self, service: AuthentificationService | None = None):
        self._service = service or AuthentificationService()

    def valider(self, username: str | None, mot_de_passe: str | None) -> ResultatConnexion:
        username, mot_de_passe = (username or "").strip(), (mot_de_passe or "").strip()   # trim comme en Java
        if not username or not mot_de_passe:
            return ResultatConnexion(Statut.CHAMPS_VIDES, MSG_CHAMPS_VIDES)
        try:
            compte = self._service.authentifier(username, mot_de_passe)
        except Exception:                      # base absente, verrouillée, corrompue...
            return ResultatConnexion(Statut.ERREUR, MSG_ERREUR)
        if compte is None:
            return ResultatConnexion(Statut.REFUSE, MSG_REFUSE)
        return ResultatConnexion(Statut.SUCCES, MSG_SUCCES, compte)

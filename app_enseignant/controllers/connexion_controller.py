"""Contrôleurs de l'écran de connexion et du tableau de bord Enseignant."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app_enseignant.services.authentification_service import AuthentificationService
from app_enseignant.services.tableau_de_bord_service import TableauDeBordService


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
    compte: dict | None = None

    @property
    def reussi(self) -> bool:
        return self.statut is Statut.SUCCES


class ConnexionController:
    def __init__(self, service: AuthentificationService | None = None):
        self._service = service or AuthentificationService()

    def valider(self, username: str | None, mot_de_passe: str | None) -> ResultatConnexion:
        username = (username or "").strip()
        mot_de_passe = (mot_de_passe or "").strip()

        if not username or not mot_de_passe:
            return ResultatConnexion(Statut.CHAMPS_VIDES, MSG_CHAMPS_VIDES)

        try:
            compte = self._service.authentifier(username, mot_de_passe)
        except Exception:
            return ResultatConnexion(Statut.ERREUR, MSG_ERREUR)

        if compte is None:
            return ResultatConnexion(Statut.REFUSE, MSG_REFUSE)

        return ResultatConnexion(Statut.SUCCES, MSG_SUCCES, compte)


class TableauDeBordController:
    def __init__(self, service: TableauDeBordService | None = None):
        self._service = service or TableauDeBordService()

    def charger_donnees(self, id_enseignant: int) -> dict:
        """Charge les données du tableau de bord de l'enseignant."""
        return self._service.charger_tableau_de_bord(id_enseignant)
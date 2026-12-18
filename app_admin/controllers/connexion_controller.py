"""Contrôleur de connexion de l'administrateur : mêmes messages que l'application Responsable, plus le blocage."""
from __future__ import annotations

from app_admin.services.authentification_service import AuthentificationAdminService, CompteBloque
from app_responsable.controllers.connexion_controller import (
    MSG_CHAMPS_VIDES, MSG_ERREUR, MSG_REFUSE, MSG_SUCCES, ResultatConnexion, Statut,
)


def message_blocage(minutes: int) -> str:
    return (f"Compte bloqué après 5 tentatives échouées. Réessayez dans {minutes} minute{'s' if minutes > 1 else ''} "
            "ou contactez un autre administrateur.")


class ConnexionAdminController:
    def __init__(self, service: AuthentificationAdminService | None = None):
        self._service = service or AuthentificationAdminService()

    def valider(self, username: str | None, mot_de_passe: str | None) -> ResultatConnexion:
        username, mot_de_passe = (username or "").strip(), (mot_de_passe or "").strip()
        if not username or not mot_de_passe:
            return ResultatConnexion(Statut.CHAMPS_VIDES, MSG_CHAMPS_VIDES)
        try:
            compte = self._service.authentifier(username, mot_de_passe)
        except CompteBloque as e:
            return ResultatConnexion(Statut.REFUSE, message_blocage(e.minutes_restantes))
        except Exception:
            return ResultatConnexion(Statut.ERREUR, MSG_ERREUR)
        if compte is None:
            return ResultatConnexion(Statut.REFUSE, MSG_REFUSE)
        return ResultatConnexion(Statut.SUCCES, MSG_SUCCES, compte)

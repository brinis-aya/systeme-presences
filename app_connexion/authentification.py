"""Authentification unique, à partir des contrôleurs existants de chaque espace."""
from __future__ import annotations

from app_admin.controllers.connexion_controller import ConnexionAdminController
from app_enseignant.controllers.connexion_controller import ConnexionController as ConnexionEnseignant
from app_responsable.controllers.connexion_controller import ConnexionController as ConnexionResponsable

MSG_CHAMPS_VIDES = "Veuillez remplir tous les champs"
MSG_REFUSE = "Nom d'utilisateur ou mot de passe incorrect"
MSG_ERREUR = "Erreur lors de l'authentification"


class AuthentificationUnique:
    def __init__(self, controleurs: tuple | None = None):
        self._controleurs = controleurs or (("admin", ConnexionAdminController()),
                                            ("responsable", ConnexionResponsable()),
                                            ("enseignant", ConnexionEnseignant()))

    def valider(self, identifiant: str | None, mot_de_passe: str | None) -> tuple[str | None, object, str]:
        """Retourne (rôle, compte, message). Le rôle est None si la connexion échoue."""
        if not (identifiant or "").strip() or not (mot_de_passe or "").strip():
            return None, None, MSG_CHAMPS_VIDES
        echec = MSG_REFUSE
        for role, controleur in self._controleurs:
            resultat = controleur.valider(identifiant, mot_de_passe)
            if resultat.reussi:
                return role, resultat.compte, resultat.message
            if "bloqué" in resultat.message:
                echec = resultat.message
            elif resultat.statut.value == "erreur" and echec == MSG_REFUSE:
                echec = MSG_ERREUR
        return None, None, echec

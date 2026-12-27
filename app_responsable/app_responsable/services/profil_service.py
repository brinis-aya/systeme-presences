"""Profil du Responsable : coordonnées et changement de mot de passe (haché, jamais stocké en clair)."""
from __future__ import annotations

import re

from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories.responsable_repository import ResponsableRepository
from commun.utils.securite import hacher_mot_de_passe, verifier_mot_de_passe

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LONGUEUR_MIN_MOT_DE_PASSE = 8        # même seuil que la création de compte administrateur


class ProfilService:
    def __init__(self, repo: ResponsableRepository | None = None):
        self._repo = repo or ResponsableRepository()

    def lire(self, compte: CompteResponsable) -> dict:
        ligne = self._repo.trouver_par_id(compte.id)
        if ligne is None:
            raise ErreurMetier("Profil introuvable.")
        return {"username": ligne["username"], "nom": ligne["nom"] or "", "prenom": ligne["prenom"] or "",
                "email": ligne["email"] or ""}

    def modifier(self, acteur: CompteResponsable, nom: str, prenom: str, email: str) -> str:
        nom, prenom, email = nom.strip(), prenom.strip(), email.strip()
        if not nom or not prenom:
            raise ErreurMetier("Nom et prénom obligatoires.")
        if email and not EMAIL.match(email):
            raise ErreurMetier("Adresse e-mail invalide.")
        self._repo.modifier_profil(acteur, nom, prenom, email)
        return "Profil mis à jour avec succès."

    def changer_mot_de_passe(self, acteur: CompteResponsable, actuel: str, nouveau: str, confirmation: str) -> str:
        ligne = self._repo.trouver_par_id(acteur.id)
        if ligne is None:
            raise ErreurMetier("Profil introuvable.")
        if not verifier_mot_de_passe(actuel, ligne["mot_de_passe"]):
            raise ErreurMetier("Le mot de passe actuel est incorrect.")
        if len(nouveau) < LONGUEUR_MIN_MOT_DE_PASSE:
            raise ErreurMetier(f"Le nouveau mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
        if nouveau != confirmation:
            raise ErreurMetier("La confirmation ne correspond pas au nouveau mot de passe.")
        self._repo.changer_mot_de_passe(acteur, hacher_mot_de_passe(nouveau))
        return "Mot de passe modifié avec succès."

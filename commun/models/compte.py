"""Modèle de compte connecté (jamais de mot de passe dans ce modèle)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompteResponsable:
    id: int
    username: str
    nom: str | None = None
    prenom: str | None = None
    email: str | None = None

    @property
    def libelle(self) -> str:
        """Nom d'affichage : « Prénom Nom » si connu, sinon l'identifiant."""
        complet = " ".join(p for p in (self.prenom, self.nom) if p)
        return complet or self.username


@dataclass(frozen=True)
class CompteAdministrateur(CompteResponsable):
    """Compte de l'application Administrateur (mêmes champs, type distinct pour les droits)."""

"""Authentification de l'administrateur avec blocage du compte (ES-04 : 5 échecs -> 15 minutes)."""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Callable

from commun.models.compte import CompteAdministrateur
from commun.repositories.administrateur_repository import AdministrateurRepository
from commun.utils.securite import doit_etre_rehache, hacher_mot_de_passe, verifier_mot_de_passe

MAX_ECHECS = 5
DUREE_BLOCAGE = timedelta(minutes=15)
FORMAT = "%Y-%m-%d %H:%M:%S"


class CompteBloque(Exception):
    def __init__(self, minutes_restantes: int):
        super().__init__(f"Compte bloqué ({minutes_restantes} min)")
        self.minutes_restantes = minutes_restantes


class AuthentificationAdminService:
    def __init__(self, repository: AdministrateurRepository | None = None, horloge: Callable[[], datetime] = datetime.now):
        self._repo = repository or AdministrateurRepository()
        self._horloge = horloge

    def authentifier(self, username: str, mot_de_passe: str) -> CompteAdministrateur | None:
        """Compte si les identifiants sont corrects, None sinon ; lève CompteBloque pendant le blocage."""
        ligne = self._repo.trouver_par_username(username)
        if ligne is None:
            return None
        maintenant = self._horloge()
        if ligne["dateblocage"]:
            fin = datetime.strptime(ligne["dateblocage"], FORMAT) + DUREE_BLOCAGE
            if maintenant < fin:
                raise CompteBloque(math.ceil((fin - maintenant).total_seconds() / 60))
        compte = CompteAdministrateur(ligne["id"], ligne["username"], ligne["nom"], ligne["prenom"], ligne["email"])
        if not verifier_mot_de_passe(mot_de_passe, ligne["mot_de_passe"]):
            echecs = ligne["tentativesechouees"] + 1
            if echecs >= MAX_ECHECS:
                self._repo.enregistrer_echec(compte, 0, maintenant.strftime(FORMAT))
                raise CompteBloque(int(DUREE_BLOCAGE.total_seconds() // 60))
            self._repo.enregistrer_echec(compte, echecs, None)
            return None
        nouveau = hacher_mot_de_passe(mot_de_passe) if doit_etre_rehache(ligne["mot_de_passe"]) else None
        self._repo.enregistrer_succes(compte, nouveau)
        return compte

    def creer_compte(self, username: str, mot_de_passe: str, nom: str, prenom: str, email: str) -> int:
        username, email = username.strip(), email.strip().lower()
        if not all((username, mot_de_passe, nom, prenom, email)):
            raise ValueError("Identifiant, mot de passe, nom, prénom et e-mail obligatoires.")
        if self._repo.existant(username, email):
            raise ValueError("Identifiant ou e-mail déjà utilisé.")
        return self._repo.creer(username, hacher_mot_de_passe(mot_de_passe), nom, prenom, email)

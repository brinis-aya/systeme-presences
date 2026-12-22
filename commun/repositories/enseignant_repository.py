"""Accès SQL aux comptes Enseignant (connexion)."""
from __future__ import annotations

import sqlite3

from commun.repositories.compte_repository import CompteRepository


class EnseignantRepository(CompteRepository):
    def trouver_par_username(self, username: str) -> sqlite3.Row | None:
        """Enseignant actif, majuscules ignorées : l'administrateur enregistre l'identifiant en minuscules."""
        return self.trouver("enseignant", username, ignorer_casse=True)

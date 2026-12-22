"""Modèles de données pour la consultation des étudiants."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Etudiant:
    id: int
    matricule: str
    nom: str
    prenom: str
    niveau: str
    specialite: str
    groupe: str
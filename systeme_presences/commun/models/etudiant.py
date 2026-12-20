"""Étudiant tel qu'affiché : niveau et spécialité lus dans leurs référentiels."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Etudiant:
    id: int
    matricule: str
    nom: str
    prenom: str
    niveau_id: int
    niveau: str
    specialite_id: int
    specialite: str

"""Modèle représentant une séance dans l'emploi du temps."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Seance:
    id: int
    jour: str
    heure_debut: str
    heure_fin: str
    matiere: str
    salle: str
    type_seance: str
    groupe: str
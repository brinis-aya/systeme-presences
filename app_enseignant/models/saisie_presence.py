"""Modèles de données pour la saisie des présences."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EtudiantPresence:
    id: int
    matricule: str
    nom: str
    prenom: str
    statut: str = "present"


@dataclass(frozen=True)
class SeancePresence:
    id: int
    jour: str
    heure_debut: str
    heure_fin: str
    matiere: str
    salle: str
    type_seance: str
    groupe: str
    liste_id: int
    matiere_id: int
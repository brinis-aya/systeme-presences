"""Modèles de la planification et du suivi : enseignants, listes, séances, rapports de présence."""
from __future__ import annotations

from dataclasses import dataclass

JOURS_DE_COURS = ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi")   # contrainte de la table seance


@dataclass(frozen=True)
class Enseignant:
    id: int
    nom: str
    prenom: str
    email: str
    username: str

    @property
    def nom_complet(self) -> str:
        return f"{self.prenom} {self.nom}"


@dataclass(frozen=True)
class ListeEtudiants:
    id: int
    nom: str
    niveau_id: int
    niveau: str
    specialite_id: int
    specialite: str
    effectif: int


@dataclass(frozen=True)
class Seance:
    id: int
    jour: str
    heure_debut: str
    heure_fin: str
    enseignant_id: int
    enseignant: str
    matiere_id: int
    matiere: str
    salle_id: int
    salle: str
    type_id: int
    type_seance: str
    liste_id: int
    liste: str


@dataclass(frozen=True)
class RapportResume:
    id: int
    code: str | None
    nom: str | None
    date_saisie: str
    statut: str
    matiere_id: int
    matiere: str
    liste_id: int
    liste: str
    presents: int
    absents: int


@dataclass(frozen=True)
class LignePresence:
    etudiant_id: int
    matricule: str
    nom: str
    prenom: str
    statut: str


@dataclass(frozen=True)
class StatistiqueEtudiant:
    etudiant_id: int
    matricule: str
    nom: str
    prenom: str
    presents: int
    total: int


def cle_chronologique(seance: Seance) -> tuple:
    rang = JOURS_DE_COURS.index(seance.jour) if seance.jour in JOURS_DE_COURS else len(JOURS_DE_COURS)
    return rang, seance.heure_debut, seance.salle

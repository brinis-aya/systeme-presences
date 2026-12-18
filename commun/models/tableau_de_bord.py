"""Données affichées par le tableau de bord (objets immuables, sans accès à la base)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Statistiques:
    etudiants: int
    enseignants: int
    listes: int
    seances: int
    presents: int
    absents: int

    @property
    def total_presences(self) -> int:
        return self.presents + self.absents

    @property
    def taux_presence(self) -> int | None:
        """Pourcentage arrondi (0,5 arrondi vers le haut, comme Math.round en Java).

        None quand aucune présence n'est enregistrée : un taux de 0 % serait faux, il n'y a simplement pas de donnée.
        """
        if self.total_presences == 0:
            return None
        return int(self.presents * 100 / self.total_presences + 0.5)


@dataclass(frozen=True)
class CoursEnCours:
    matiere: str
    type: str
    salle: str
    debut: str
    fin: str
    enseignant: str
    classe: str


@dataclass(frozen=True)
class EtatSalles:
    libres: tuple[str, ...]
    total: int

    @property
    def nb_libres(self) -> int:
        return len(self.libres)

    @property
    def nb_occupees(self) -> int:
        return self.total - len(self.libres)


@dataclass(frozen=True)
class Activite:
    etudiant: str
    present: bool
    matiere: str
    date: str          # yyyy-MM-dd, comme dans la version Java


@dataclass(frozen=True)
class Repartition:
    libelle: str
    valeur: int


@dataclass(frozen=True)
class DonneesTableauDeBord:
    instant: datetime
    jour: str
    heure: str
    statistiques: Statistiques
    cours_en_cours: tuple[CoursEnCours, ...]
    salles: EtatSalles
    activites: tuple[Activite, ...]
    etudiants_par_classe: tuple[Repartition, ...]
    seances_par_jour: tuple[Repartition, ...]

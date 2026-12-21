"""Données affichées par le tableau de bord Enseignant (objets immuables, sans accès à la base)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from commun.models.tableau_de_bord import Repartition  # noqa: F401  (réutilisé pour les graphiques)


@dataclass(frozen=True)
class StatistiquesEnseignant:
    etudiants: int
    seances_realisees: int
    presents: int
    absents: int

    @property
    def total_presences(self) -> int:
        return self.presents + self.absents

    @property
    def taux_presence(self) -> int | None:
        """Pourcentage arrondi ; None quand aucune présence n'est enregistrée (pas de donnée, donc pas de 0 %)."""
        if self.total_presences == 0:
            return None
        return int(self.presents * 100 / self.total_presences + 0.5)


@dataclass(frozen=True)
class EtudiantAbsences:
    nom_complet: str
    matricule: str
    absences: int
    seances: int

    @property
    def taux_absence(self) -> int:
        return int(self.absences * 100 / self.seances + 0.5) if self.seances else 0


@dataclass(frozen=True)
class SeanceAVenir:
    jour: str
    debut: str
    fin: str
    matiere: str
    type: str
    salle: str
    classe: str


@dataclass(frozen=True)
class DonneesTableauDeBordEnseignant:
    instant: datetime
    jour: str
    heure: str
    statistiques: StatistiquesEnseignant
    etudiants_plus_absents: tuple[EtudiantAbsences, ...]
    presence_par_matiere: tuple[Repartition, ...]   # valeur = taux de présence en %
    evolution: tuple[Repartition, ...]              # valeur = taux de présence en % par mois
    alertes: tuple[EtudiantAbsences, ...]
    seuil_alerte: int
    prochaines_seances: tuple[SeanceAVenir, ...]
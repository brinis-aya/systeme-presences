"""Consultation des rapports de présence et statistiques (lecture seule).

Taux de présence = présents / (présents + absents), arrondi au plus proche, 0,5 vers le haut.
Affiché « — » tant qu'aucune présence n'est enregistrée (jamais 0 % par défaut). Même règle que le
tableau de bord.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable

from commun.database.connexion import connecter
from commun.models.referentiel import Element
from commun.models.scolarite import LignePresence, ListeEtudiants, RapportResume
from commun.repositories.referentiel_repository import ReferentielRepository
from commun.repositories.scolarite_repository import ListeRepository, RapportRepository
from commun.utils.tri import cle_tri


@dataclass(frozen=True)
class LigneStatistique:
    matricule: str
    nom: str
    prenom: str
    presents: int
    total: int
    taux: str


def taux_de_presence(presents: int, total: int) -> str:
    if total == 0:
        return "—"
    valeur = (Decimal(presents) * 100 / Decimal(total)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{int(valeur)} %"


class RapportService:
    def __init__(self, repository: RapportRepository | None = None, fabrique_connexion: Callable = connecter):
        self._repo = repository or RapportRepository(fabrique_connexion)
        self._matieres = ReferentielRepository("matiere", fabrique_connexion)
        self._listes = ListeRepository(fabrique_connexion)

    def matieres(self) -> list[Element]:
        return sorted(self._matieres.lister(), key=lambda e: cle_tri(e.nom))

    def listes(self) -> list[ListeEtudiants]:
        return sorted(self._listes.lister(), key=lambda l: cle_tri(l.nom))

    def rapports(self, matiere_id: int | None = None, liste_id: int | None = None) -> list[RapportResume]:
        return self._repo.lister(matiere_id, liste_id)

    def detail(self, id_rapport: int) -> list[LignePresence]:
        return self._repo.detail(id_rapport)

    def statistiques(self, matiere_id: int | None = None, liste_id: int | None = None) -> list[LigneStatistique]:
        return [LigneStatistique(s.matricule, s.nom, s.prenom, s.presents, s.total,
                                 taux_de_presence(s.presents, s.total))
                for s in self._repo.statistiques(matiere_id, liste_id)]

    @staticmethod
    def taux_rapport(rapport: RapportResume) -> str:
        return taux_de_presence(rapport.presents, rapport.presents + rapport.absents)

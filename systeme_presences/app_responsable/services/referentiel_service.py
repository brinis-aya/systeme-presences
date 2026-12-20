"""Règles métier des référentiels du Responsable : niveaux, spécialités, matières et salles.

- Le nom est obligatoire (espaces de début et de fin retirés).
- Deux éléments ne peuvent pas porter le même nom, majuscules et minuscules confondues (« M1 » = « m1 »).
- Un niveau doit être L1, L2, L3, M1, M2 ou D1 à D3 (règle indiquée dans schema.sql) ; il est mis en majuscules.
- Un élément déjà utilisé par d'autres données (séances, étudiants, listes...) ne peut pas être supprimé :
  la base l'interdit (clés étrangères RESTRICT) et le service le signale par un message clair.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from commun.models.referentiel import Element
from commun.repositories.referentiel_repository import ReferentielRepository, violation_d_integrite, violation_d_unicite
from commun.utils.tri import cle_tri

MOTIF_NIVEAU = re.compile(r"^(L[1-3]|M[12]|D[1-3])$")


class ErreurReferentiel(ValueError):
    """Règle non respectée. Le message est destiné à l'utilisateur."""


def regle_nom_obligatoire(nom: str) -> str:
    nom = (nom or "").strip()
    if not nom:
        raise ErreurReferentiel("Le nom est obligatoire.")
    return nom


def regle_niveau(nom: str) -> str:
    nom = regle_nom_obligatoire(nom).upper()
    if not MOTIF_NIVEAU.match(nom):
        raise ErreurReferentiel("Un niveau doit être L1, L2, L3, M1, M2 ou D1, D2, D3.")
    return nom


@dataclass(frozen=True)
class ConfigReferentiel:
    table: str
    regle_nom: Callable[[str], str] = regle_nom_obligatoire


NIVEAUX = ConfigReferentiel("niveau", regle_niveau)
SPECIALITES = ConfigReferentiel("specialite")
MATIERES = ConfigReferentiel("matiere")
SALLES = ConfigReferentiel("salle")


class ReferentielService:
    def __init__(self, config: ConfigReferentiel, repository: ReferentielRepository | None = None):
        self._config = config
        self._repo = repository or ReferentielRepository(config.table)

    def lister(self, recherche: str = "") -> list[Element]:
        motif = (recherche or "").strip().casefold()
        elements = [e for e in self._repo.lister() if motif in e.nom.casefold()]
        return sorted(elements, key=lambda e: cle_tri(e.nom))

    def ajouter(self, nom: str) -> None:
        nom = self._config.regle_nom(nom)
        self._verifier_unicite(nom)
        self._ecrire(lambda: self._repo.ajouter(nom), nom)

    def modifier(self, element: Element, nom: str) -> None:
        nom = self._config.regle_nom(nom)
        self._verifier_unicite(nom, exclu_id=element.id)
        self._ecrire(lambda: self._repo.modifier(element.id, nom), nom)

    def supprimer(self, element: Element) -> None:
        try:
            self._repo.supprimer(element.id)
        except Exception as exc:
            if violation_d_integrite(exc):
                raise ErreurReferentiel(
                    f"« {element.nom} » ne peut pas être supprimé : il est utilisé par d'autres données.") from exc
            raise

    def _verifier_unicite(self, nom: str, exclu_id: int | None = None) -> None:
        for existant in self._repo.lister():
            if existant.id != exclu_id and existant.nom.casefold() == nom.casefold():
                raise ErreurReferentiel(f"Il existe déjà un élément nommé « {existant.nom} ».")

    def _ecrire(self, action: Callable[[], None], nom: str) -> None:
        try:
            action()
        except Exception as exc:          # écritures simultanées : la base refuse le doublon
            if violation_d_unicite(exc):
                raise ErreurReferentiel(f"Il existe déjà un élément nommé « {nom} ».") from exc
            raise ErreurReferentiel(message_ecriture(exc)) from exc

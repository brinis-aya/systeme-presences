"""Export de l'emploi du temps de l'enseignant (grille hebdomadaire) en Excel ou en PDF.

Transforme les séances déjà chargées en blocs de grille ; la génération des fichiers
est faite par commun/utils/export_grille.py. Aucune requête SQL ici.
"""
from __future__ import annotations

from typing import Iterable, Sequence

from app_enseignant.models.emploi_du_temps import Seance
from commun.utils import export_grille
from commun.utils.export_grille import BlocGrille, Creneau
from commun.utils.theme import Couleurs

TITRE = "Emploi du temps"
BASE_NOM_FICHIER = "emploi_du_temps"

COULEURS_TYPES = {
    "COUR": Couleurs.PRIMAIRE,
    "TD": Couleurs.AVERTISSEMENT,
    "TP": Couleurs.SUCCES,
}


def construire_grille(seances: Iterable[Seance]) -> tuple[list[Creneau], dict[tuple[str, Creneau], list[BlocGrille]]]:
    """Créneaux (ceux des séances enregistrées) et contenu de chaque case (jour, créneau)."""
    seances = list(seances)
    creneaux = sorted({(s.heure_debut, s.heure_fin) for s in seances})
    cases: dict[tuple[str, Creneau], list[BlocGrille]] = {}
    for s in seances:
        bloc = BlocGrille(
            etiquette=s.type_seance,
            titre=s.matiere,
            details=(f"Salle {s.salle}", s.groupe),
            couleur=COULEURS_TYPES.get(s.type_seance.upper(), Couleurs.INFO),
        )
        cases.setdefault((s.jour, (s.heure_debut, s.heure_fin)), []).append(bloc)
    return creneaux, cases


def _infos(seances: Sequence[Seance]) -> list[str]:
    return [f"{len(seances)} séance(s) par semaine"]


def exporter_excel(seances: Sequence[Seance], jours: Sequence[str]) -> bytes:
    creneaux, cases = construire_grille(seances)
    return export_grille.exporter_grille_excel(TITRE, jours, creneaux, cases, infos=_infos(seances))


def exporter_pdf(seances: Sequence[Seance], jours: Sequence[str]) -> bytes:
    creneaux, cases = construire_grille(seances)
    return export_grille.exporter_grille_pdf(TITRE, jours, creneaux, cases, infos=_infos(seances))


def nom_fichier(extension: str) -> str:
    return export_grille.nom_fichier(BASE_NOM_FICHIER, extension)

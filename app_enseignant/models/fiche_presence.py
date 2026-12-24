"""Modèles de la fiche de présence d'une séance (étudiants × dates)."""

from __future__ import annotations

from dataclasses import dataclass

PRESENT = "present"
RETARD = "retard"
ABSENT = "absent"
NON_EVALUE = "non_evalue"        # affiché « — », exclu du taux
STATUTS = (PRESENT, RETARD, ABSENT)


@dataclass(frozen=True)
class Creneau:
    """Un créneau hebdomadaire de la liste (une séance de l'emploi du temps)."""
    id: int
    jour: str
    heure_debut: str
    heure_fin: str
    salle: str


@dataclass(frozen=True)
class SeanceFiche:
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
    # tous les créneaux de la même liste, matière et type : ils partagent UNE seule fiche
    creneaux: tuple[Creneau, ...] = ()


@dataclass(frozen=True)
class ColonneDate:
    """Une date de séance qui a eu lieu (un rapport)."""
    rapport_id: int
    date: str                      # 'YYYY-MM-DD'
    heure: str = ""                # 'HH:MM', pour distinguer deux séances d'un même jour
    absence_implicite: bool = True   # False : sans ligne de présence, la case n'est pas une absence


@dataclass(frozen=True)
class CellulePresence:
    rapport_id: int
    statut: str                    # present | retard | absent
    minutes_retard: int | None = None
    source: str | None = None      # badge | manuel | None (aucune ligne en base)
    implicite: bool = False        # True : aucune ligne de présence, affiché comme absent
    heure_entree: str | None = None   # 'HH:MM', badgeage d'entrée
    heure_sortie: str | None = None   # 'HH:MM', badgeage de sortie


@dataclass(frozen=True)
class LigneEtudiant:
    etudiant_id: int
    matricule: str
    nom: str
    prenom: str
    cellules: tuple[CellulePresence, ...]

    @property
    def nb_present(self) -> int:
        return sum(
            1 for c in self.cellules
            if c.statut in (PRESENT, "sortie_non_badgee")
        )

    @property
    def nb_retard(self) -> int:
        return sum(1 for c in self.cellules if c.statut == RETARD)

    @property
    def nb_absent(self) -> int:
        return sum(1 for c in self.cellules if c.statut == ABSENT)

    @property
    def taux_presence(self) -> float | None:
        """Pourcentage de séances où l'étudiant était là (un retard compte comme présent)."""
        evaluees = sum(1 for c in self.cellules if c.statut != NON_EVALUE)
        if not evaluees:
            return None
        return round(100 * (self.nb_present + self.nb_retard) / evaluees, 1)


@dataclass(frozen=True)
class FichePresence:
    seance: SeanceFiche
    colonnes: tuple[ColonneDate, ...]
    lignes: tuple[LigneEtudiant, ...]


@dataclass(frozen=True)
class EntreeJournal:
    id: int
    rapport_id: int
    date_seance: str
    etudiant_id: int
    matricule: str
    nom: str
    prenom: str
    enseignant: str | None
    ancien_statut: str | None
    ancien_minutes: int | None
    nouveau_statut: str
    nouveau_minutes: int | None
    motif: str | None
    date_modification: str
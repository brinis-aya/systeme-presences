"""Règles de l'emploi du temps : planification des séances avec contrôle des conflits.

- Jour parmi les jours de cours (Dimanche à Samedi, contrainte de la base).
- Heures au format HH:MM, début strictement avant la fin.
- Enseignant, matière, salle, type et liste obligatoires et existants.
- Conflit refusé : une même salle ou un même enseignant ne peut pas avoir deux séances qui se chevauchent
  le même jour (règle RG-11). Le message nomme la séance en cause.
"""
from __future__ import annotations

import re
from typing import Callable

from commun.database.connexion import connecter
from commun.models.scolarite import JOURS_DE_COURS, Seance, cle_chronologique
from commun.repositories.referentiel_repository import ReferentielRepository, message_ecriture
from commun.repositories.scolarite_repository import EnseignantRepository, ListeRepository, SeanceRepository

MOTIF_HEURE = re.compile(r"([01][0-9]|2[0-3]):([0-5][0-9])")


class ErreurSeance(ValueError):
    """Règle non respectée. Le message est destiné à l'utilisateur."""


def regle_heure(valeur: str, libelle: str) -> str:
    valeur = (valeur or "").strip()
    if not MOTIF_HEURE.fullmatch(valeur):
        raise ErreurSeance(f"L'heure de {libelle} doit être au format HH:MM (ex. 08:30).")
    return valeur


def minutes(heure: str) -> int:
    heures, mn = heure.split(":")
    return int(heures) * 60 + int(mn)


def _reference(valeur, ids: set[int], libelle: str) -> int:
    if valeur is None:
        raise ErreurSeance(f"Choisissez un {libelle}.")
    if int(valeur) not in ids:
        raise ErreurSeance(f"Le {libelle} choisi n'existe pas.")
    return int(valeur)


class SeanceService:
    def __init__(self, repository: SeanceRepository | None = None, fabrique_connexion: Callable = connecter):
        self._repo = repository or SeanceRepository(fabrique_connexion)
        self._enseignants = EnseignantRepository(fabrique_connexion)
        self._matieres = ReferentielRepository("matiere", fabrique_connexion)
        self._salles = ReferentielRepository("salle", fabrique_connexion)
        self._listes = ListeRepository(fabrique_connexion)

    def jours(self) -> tuple[str, ...]:
        return JOURS_DE_COURS

    def options(self) -> dict[str, list[tuple[int, str]]]:
        """Choix proposés dans les listes déroulantes : (identifiant, libellé)."""
        return {
            "enseignants": [(e.id, e.nom_complet) for e in self._enseignants.lister()],
            "matieres": [(m.id, m.nom) for m in self._matieres.lister()],
            "salles": [(s.id, s.nom) for s in self._salles.lister()],
            "types": [(t.id, t.nom) for t in self._repo.types()],
            "listes": [(l.id, l.nom) for l in self._listes.lister()],
        }

    def lister(self) -> list[Seance]:
        return sorted(self._repo.lister(), key=cle_chronologique)

    def ajouter(self, *, jour: str, heure_debut: str, heure_fin: str, enseignant_id, matiere_id, salle_id,
                type_id, liste_id) -> None:
        donnees = self._valider(None, jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id, liste_id)
        self._ecrire(lambda: self._repo.ajouter(*donnees))

    def modifier(self, id_seance: int, *, jour: str, heure_debut: str, heure_fin: str, enseignant_id, matiere_id,
                 salle_id, type_id, liste_id) -> None:
        donnees = self._valider(id_seance, jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id,
                                type_id, liste_id)
        self._ecrire(lambda: self._repo.modifier(id_seance, *donnees))

    def supprimer(self, seance: Seance) -> None:
        self._repo.supprimer(seance.id)

    def _valider(self, exclu_id, jour, heure_debut, heure_fin, enseignant_id, matiere_id, salle_id, type_id,
                 liste_id) -> tuple:
        if jour not in JOURS_DE_COURS:
            raise ErreurSeance("Choisissez un jour.")
        debut = regle_heure(heure_debut, "début")
        fin = regle_heure(heure_fin, "fin")
        if minutes(debut) >= minutes(fin):
            raise ErreurSeance("L'heure de fin doit être après l'heure de début.")
        enseignant = _reference(enseignant_id, {e.id for e in self._enseignants.lister()}, "enseignant")
        matiere = _reference(matiere_id, {m.id for m in self._matieres.lister()}, "matière")
        salle = _reference(salle_id, {s.id for s in self._salles.lister()}, "salle")
        type_ = _reference(type_id, {t.id for t in self._repo.types()}, "type de séance")
        liste = _reference(liste_id, {l.id for l in self._listes.lister()}, "liste")
        for autre in self._repo.lister():
            if autre.id == exclu_id or autre.jour != jour:
                continue
            if not (minutes(debut) < minutes(autre.heure_fin) and minutes(autre.heure_debut) < minutes(fin)):
                continue
            if autre.salle_id == salle:
                raise ErreurSeance(f"La salle {autre.salle} est déjà occupée le {jour} de {autre.heure_debut} à "
                                   f"{autre.heure_fin} ({autre.matiere}).")
            if autre.enseignant_id == enseignant:
                raise ErreurSeance(f"{autre.enseignant} a déjà un cours le {jour} de {autre.heure_debut} à "
                                   f"{autre.heure_fin} ({autre.matiere}).")
        return jour, debut, fin, enseignant, matiere, salle, type_, liste

    def _ecrire(self, action: Callable[[], None]) -> None:
        try:
            action()
        except Exception as exc:
            raise ErreurSeance(message_ecriture(exc)) from exc

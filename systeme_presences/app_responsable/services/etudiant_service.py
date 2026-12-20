"""Règles métier de la gestion des étudiants (Responsable).

- Matricule obligatoire, chiffres uniquement, unique. La longueur n'est pas imposée : une fiche
  existante a un matricule d'un seul chiffre.
- Nom et prénom obligatoires (espaces de début et de fin retirés).
- Niveau et spécialité obligatoires, et doivent exister dans leurs référentiels.
- Supprimer un étudiant supprime aussi son appartenance aux listes et ses présences (ON DELETE CASCADE) :
  le message de confirmation indique combien il y en a.
- Export Excel de la liste affichée ; le matricule reste du texte, donc ses zéros de tête sont conservés.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Callable

from openpyxl import Workbook
from openpyxl.styles import Font

from commun.database.connexion import connecter
from commun.models.etudiant import Etudiant
from commun.models.referentiel import Element
from commun.repositories.etudiant_repository import EtudiantRepository
from commun.repositories.referentiel_repository import (
    ReferentielRepository, message_ecriture, violation_d_unicite,
)
from commun.utils.tri import cle_tri

MOTIF_MATRICULE = re.compile(r"[0-9]+")
ENTETES_EXPORT = ("Matricule", "Nom", "Prénom", "Niveau", "Spécialité")


class ErreurEtudiant(ValueError):
    """Règle non respectée. Le message est destiné à l'utilisateur."""


def regle_matricule(valeur: str) -> str:
    valeur = (valeur or "").strip()
    if not valeur:
        raise ErreurEtudiant("Le matricule est obligatoire.")
    if not MOTIF_MATRICULE.fullmatch(valeur):
        raise ErreurEtudiant("Le matricule ne doit contenir que des chiffres.")
    return valeur


def regle_texte(valeur: str, libelle: str) -> str:
    valeur = (valeur or "").strip()
    if not valeur:
        raise ErreurEtudiant(f"Le {libelle} est obligatoire.")
    return valeur


def _compte(n: int, singulier: str, pluriel: str) -> str:
    return f"{n} {singulier if n == 1 else pluriel}"


class EtudiantService:
    def __init__(self, repository: EtudiantRepository | None = None,
                 fabrique_connexion: Callable = connecter):
        self._repo = repository or EtudiantRepository(fabrique_connexion)
        self._niveaux = ReferentielRepository("niveau", fabrique_connexion)
        self._specialites = ReferentielRepository("specialite", fabrique_connexion)

    # ----- lecture ---------------------------------------------------------
    def niveaux(self) -> list[Element]:
        return sorted(self._niveaux.lister(), key=lambda e: cle_tri(e.nom))

    def specialites(self) -> list[Element]:
        return sorted(self._specialites.lister(), key=lambda e: cle_tri(e.nom))

    def lister(self, recherche: str = "") -> list[Etudiant]:
        motif = (recherche or "").strip().casefold()
        etudiants = [e for e in self._repo.lister()
                     if motif in " ".join((e.matricule, e.nom, e.prenom, e.niveau, e.specialite)).casefold()]
        return sorted(etudiants, key=lambda e: (cle_tri(e.nom), cle_tri(e.prenom)))

    # ----- écritures -----------------------------------------------------------
    def ajouter(self, *, matricule: str, nom: str, prenom: str, niveau_id, specialite_id) -> None:
        donnees = self._valider(None, matricule, nom, prenom, niveau_id, specialite_id)
        self._ecrire(lambda: self._repo.ajouter(*donnees))

    def modifier(self, id_etudiant: int, *, matricule: str, nom: str, prenom: str, niveau_id, specialite_id) -> None:
        donnees = self._valider(id_etudiant, matricule, nom, prenom, niveau_id, specialite_id)
        self._ecrire(lambda: self._repo.modifier(id_etudiant, *donnees))

    def supprimer(self, etudiant: Etudiant) -> None:
        self._repo.supprimer(etudiant.id)

    def resume_suppression(self, etudiant: Etudiant) -> str:
        """Texte de confirmation : dit quelles données liées disparaîtront avec l'étudiant."""
        listes, presences = self._repo.compter_dependances(etudiant.id)
        cible = f"« {etudiant.prenom} {etudiant.nom} » ({etudiant.matricule})"
        if listes == 0 and presences == 0:
            return f"Supprimer {cible} ? Aucune liste ni présence n'est liée à cet étudiant."
        return (f"Supprimer {cible} ? Il est inscrit dans {_compte(listes, 'liste', 'listes')} et a "
                f"{_compte(presences, 'présence enregistrée', 'présences enregistrées')} : ces données seront "
                f"supprimées aussi. Cette action est définitive.")

    # ----- export ------------------------------------------------------------
    def exporter(self, dossier: Path, recherche: str = "", *, maintenant: datetime | None = None) -> tuple[Path, int]:
        etudiants = self.lister(recherche)
        dossier.mkdir(parents=True, exist_ok=True)
        horodatage = (maintenant or datetime.now()).strftime("%Y%m%d_%H%M%S")
        chemin = dossier / f"etudiants_{horodatage}.xlsx"
        classeur = Workbook()
        feuille = classeur.active
        feuille.title = "Étudiants"
        feuille.append(list(ENTETES_EXPORT))
        for cellule in feuille[1]:
            cellule.font = Font(bold=True)
        for e in etudiants:
            feuille.append([e.matricule, e.nom, e.prenom, e.niveau, e.specialite])
        for colonne, largeur in zip("ABCDE", (14, 24, 24, 12, 22)):
            feuille.column_dimensions[colonne].width = largeur
        classeur.save(chemin)
        return chemin, len(etudiants)

    # ----- règles internes ---------------------------------------------------
    def _valider(self, exclu_id, matricule, nom, prenom, niveau_id, specialite_id) -> tuple:
        matricule = regle_matricule(matricule)
        nom = regle_texte(nom, "nom")
        prenom = regle_texte(prenom, "prénom")
        niveau_id = self._reference(niveau_id, self._niveaux, "niveau")
        specialite_id = self._reference(specialite_id, self._specialites, "spécialité")
        for existant in self._repo.lister():
            if existant.id != exclu_id and existant.matricule == matricule:
                raise ErreurEtudiant(f"Le matricule {matricule} appartient déjà à un autre étudiant.")
        return matricule, nom, prenom, niveau_id, specialite_id

    @staticmethod
    def _reference(valeur, repo: ReferentielRepository, libelle: str) -> int:
        if valeur is None:
            raise ErreurEtudiant(f"Choisissez un {libelle}.")
        if int(valeur) not in {e.id for e in repo.lister()}:
            raise ErreurEtudiant(f"Le {libelle} choisi n'existe pas.")
        return int(valeur)

    def _ecrire(self, action: Callable[[], None]) -> None:
        try:
            action()
        except Exception as exc:          # écritures simultanées : la base refuse le doublon de matricule
            if violation_d_unicite(exc):
                raise ErreurEtudiant("Ce matricule existe déjà.") from exc
            raise ErreurEtudiant(message_ecriture(exc)) from exc

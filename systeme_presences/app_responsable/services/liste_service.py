"""Règles métier des listes d'étudiants et de leurs membres.

- Nom obligatoire, unique (majuscules ignorées) ; niveau et spécialité obligatoires et existants.
- Un étudiant ne figure qu'une fois dans une liste.
- Une liste utilisée par des séances ou des rapports ne peut pas être supprimée (clés étrangères RESTRICT).
- Retirer un membre ne supprime que son appartenance à la liste, pas l'étudiant.
"""
from __future__ import annotations

from typing import Callable

from commun.database.connexion import connecter
from commun.models.etudiant import Etudiant
from commun.models.referentiel import Element
from commun.models.scolarite import ListeEtudiants
from commun.repositories.etudiant_repository import EtudiantRepository
from commun.repositories.referentiel_repository import (
    ReferentielRepository, message_ecriture, violation_d_integrite, violation_d_unicite,
)
from commun.repositories.scolarite_repository import ListeRepository
from commun.utils.tri import cle_tri


class ErreurListe(ValueError):
    """Règle non respectée. Le message est destiné à l'utilisateur."""


def _nom(valeur: str) -> str:
    valeur = (valeur or "").strip()
    if not valeur:
        raise ErreurListe("Le nom de la liste est obligatoire.")
    return valeur


def _reference(valeur, ids: set[int], libelle: str) -> int:
    if valeur is None:
        raise ErreurListe(f"Choisissez un {libelle}.")
    if int(valeur) not in ids:
        raise ErreurListe(f"Le {libelle} choisi n'existe pas.")
    return int(valeur)


class ListeService:
    def __init__(self, repository: ListeRepository | None = None, etudiants: EtudiantRepository | None = None,
                 fabrique_connexion: Callable = connecter):
        self._repo = repository or ListeRepository(fabrique_connexion)
        self._etudiants = etudiants or EtudiantRepository(fabrique_connexion)
        self._niveaux = ReferentielRepository("niveau", fabrique_connexion)
        self._specialites = ReferentielRepository("specialite", fabrique_connexion)

    def niveaux(self) -> list[Element]:
        return sorted(self._niveaux.lister(), key=lambda e: cle_tri(e.nom))

    def specialites(self) -> list[Element]:
        return sorted(self._specialites.lister(), key=lambda e: cle_tri(e.nom))

    def lister(self, recherche: str = "") -> list[ListeEtudiants]:
        motif = (recherche or "").strip().casefold()
        listes = [l for l in self._repo.lister()
                  if motif in " ".join((l.nom, l.niveau, l.specialite)).casefold()]
        return sorted(listes, key=lambda l: cle_tri(l.nom))

    def ajouter(self, *, nom: str, niveau_id, specialite_id) -> None:
        donnees = self._valider(None, nom, niveau_id, specialite_id)
        self._ecrire(lambda: self._repo.ajouter(*donnees), f"Une liste nommée « {donnees[0]} » existe déjà.")

    def modifier(self, id_liste: int, *, nom: str, niveau_id, specialite_id) -> None:
        donnees = self._valider(id_liste, nom, niveau_id, specialite_id)
        self._ecrire(lambda: self._repo.modifier(id_liste, *donnees), f"Une liste nommée « {donnees[0]} » existe déjà.")

    def supprimer(self, liste: ListeEtudiants) -> None:
        try:
            self._repo.supprimer(liste.id)
        except Exception as exc:
            if violation_d_integrite(exc):
                raise ErreurListe(f"« {liste.nom} » ne peut pas être supprimée : elle est utilisée par des séances "
                                  f"ou des rapports.") from exc
            raise

    def membres(self, liste: ListeEtudiants) -> list[Etudiant]:
        ids = self._repo.membres_ids(liste.id)
        return sorted((e for e in self._etudiants.lister() if e.id in ids),
                      key=lambda e: (cle_tri(e.nom), cle_tri(e.prenom)))

    def hors_liste(self, liste: ListeEtudiants) -> list[Etudiant]:
        ids = self._repo.membres_ids(liste.id)
        return sorted((e for e in self._etudiants.lister() if e.id not in ids),
                      key=lambda e: (cle_tri(e.nom), cle_tri(e.prenom)))

    def ajouter_membre(self, liste: ListeEtudiants, id_etudiant) -> None:
        if id_etudiant is None:
            raise ErreurListe("Choisissez un étudiant.")
        id_etudiant = int(id_etudiant)
        if id_etudiant not in {e.id for e in self._etudiants.lister()}:
            raise ErreurListe("Cet étudiant n'existe pas.")
        if id_etudiant in self._repo.membres_ids(liste.id):
            raise ErreurListe("Cet étudiant est déjà dans la liste.")
        self._ecrire(lambda: self._repo.ajouter_membre(liste.id, id_etudiant), "Cet étudiant est déjà dans la liste.")

    def retirer_membre(self, liste: ListeEtudiants, id_etudiant: int) -> None:
        self._repo.retirer_membre(liste.id, id_etudiant)

    def _valider(self, exclu_id, nom, niveau_id, specialite_id) -> tuple:
        nom = _nom(nom)
        niveau = _reference(niveau_id, {e.id for e in self._niveaux.lister()}, "niveau")
        specialite = _reference(specialite_id, {e.id for e in self._specialites.lister()}, "spécialité")
        for existante in self._repo.lister():
            if existante.id != exclu_id and existante.nom.casefold() == nom.casefold():
                raise ErreurListe(f"Une liste nommée « {existante.nom} » existe déjà.")
        return nom, niveau, specialite

    def _ecrire(self, action: Callable[[], None], message_doublon: str) -> None:
        try:
            action()
        except Exception as exc:
            if violation_d_unicite(exc):
                raise ErreurListe(message_doublon) from exc
            raise ErreurListe(message_ecriture(exc)) from exc

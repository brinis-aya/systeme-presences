"""Règles métier des enseignants : coordonnées, identifiant de connexion et mot de passe haché.

- Nom et prénom obligatoires.
- Adresse e-mail valide, enregistrée en minuscules, unique.
- Identifiant de connexion en minuscules (lettres sans accent, chiffres, _ . -), unique.
- Mot de passe : obligatoire à la création, au moins 6 caractères ; à la modification, vide = inchangé.
  Il est toujours stocké haché.
- Supprimer un enseignant supprime aussi ses séances (ON DELETE CASCADE) : la confirmation l'indique.
"""
from __future__ import annotations

import re
from typing import Callable

from commun.database.connexion import connecter
from commun.models.scolarite import Enseignant, Seance, cle_chronologique
from commun.repositories.referentiel_repository import message_ecriture, violation_d_unicite
from commun.repositories.scolarite_repository import EnseignantRepository, SeanceRepository
from commun.utils.securite import hacher_mot_de_passe
from commun.utils.tri import cle_tri

MOTIF_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
MOTIF_IDENTIFIANT = re.compile(r"[a-z0-9_.-]+")
LONGUEUR_MIN_MOT_DE_PASSE = 6


class ErreurEnseignant(ValueError):
    """Règle non respectée. Le message est destiné à l'utilisateur."""


def _texte(valeur: str, libelle: str) -> str:
    valeur = (valeur or "").strip()
    if not valeur:
        raise ErreurEnseignant(f"Le {libelle} est obligatoire.")
    return valeur


def regle_email(valeur: str) -> str:
    valeur = (valeur or "").strip().lower()
    if not MOTIF_EMAIL.fullmatch(valeur):
        raise ErreurEnseignant("L'adresse e-mail n'est pas valide.")
    return valeur


def regle_identifiant(valeur: str) -> str:
    valeur = (valeur or "").strip().lower()
    if not valeur:
        raise ErreurEnseignant("L'identifiant de connexion est obligatoire.")
    if not MOTIF_IDENTIFIANT.fullmatch(valeur):
        raise ErreurEnseignant("L'identifiant ne doit contenir que des lettres sans accent, des chiffres, _ . ou -.")
    return valeur


def regle_mot_de_passe(valeur: str, obligatoire: bool) -> str | None:
    valeur = (valeur or "").strip()
    if not valeur:
        if obligatoire:
            raise ErreurEnseignant("Le mot de passe est obligatoire.")
        return None
    if len(valeur) < LONGUEUR_MIN_MOT_DE_PASSE:
        raise ErreurEnseignant(f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères.")
    return valeur


class EnseignantService:
    def __init__(self, repository: EnseignantRepository | None = None, seances: SeanceRepository | None = None,
                 fabrique_connexion: Callable = connecter):
        self._repo = repository or EnseignantRepository(fabrique_connexion)
        self._seances = seances or SeanceRepository(fabrique_connexion)

    def lister(self, recherche: str = "") -> list[Enseignant]:
        motif = (recherche or "").strip().casefold()
        enseignants = [e for e in self._repo.lister()
                       if motif in " ".join((e.nom, e.prenom, e.email, e.username)).casefold()]
        return sorted(enseignants, key=lambda e: (cle_tri(e.nom), cle_tri(e.prenom)))

    def ajouter(self, *, nom: str, prenom: str, email: str, username: str, mot_de_passe: str) -> None:
        donnees = self._valider(None, nom, prenom, email, username, mot_de_passe, obligatoire=True)
        self._ecrire(lambda: self._repo.ajouter(*donnees[:4], donnees[4]))

    def modifier(self, id_enseignant: int, *, nom: str, prenom: str, email: str, username: str,
                 mot_de_passe: str = "") -> None:
        donnees = self._valider(id_enseignant, nom, prenom, email, username, mot_de_passe, obligatoire=False)
        self._ecrire(lambda: self._repo.modifier(id_enseignant, *donnees[:4], donnees[4]))

    def supprimer(self, enseignant: Enseignant) -> None:
        self._repo.supprimer(enseignant.id)

    def resume_suppression(self, enseignant: Enseignant) -> str:
        n = self._repo.compter_seances(enseignant.id)
        cible = f"« {enseignant.nom_complet} »"
        if n == 0:
            return f"Supprimer {cible} ? Aucune séance n'est liée à cet enseignant."
        return (f"Supprimer {cible} ? Ses {n} séance(s) de l'emploi du temps seront supprimées aussi. "
                f"Cette action est définitive.")

    def emploi_du_temps(self, enseignant: Enseignant) -> list[Seance]:
        seances = [s for s in self._seances.lister() if s.enseignant_id == enseignant.id]
        return sorted(seances, key=cle_chronologique)

    def _valider(self, exclu_id, nom, prenom, email, username, mot_de_passe, *, obligatoire: bool) -> tuple:
        nom = _texte(nom, "nom")
        prenom = _texte(prenom, "prénom")
        email = regle_email(email)
        identifiant = regle_identifiant(username)
        mdp = regle_mot_de_passe(mot_de_passe, obligatoire)
        for existant in self._repo.lister():
            if existant.id == exclu_id:
                continue
            if existant.email.lower() == email:
                raise ErreurEnseignant("Cette adresse e-mail est déjà utilisée.")
            if existant.username.lower() == identifiant:
                raise ErreurEnseignant("Cet identifiant est déjà utilisé.")
        hache = hacher_mot_de_passe(mdp) if mdp else None
        return nom, prenom, email, identifiant, hache

    def _ecrire(self, action: Callable[[], None]) -> None:
        try:
            action()
        except Exception as exc:
            if violation_d_unicite(exc):
                raise ErreurEnseignant("Cette adresse e-mail ou cet identifiant est déjà utilisé.") from exc
            raise ErreurEnseignant(message_ecriture(exc)) from exc

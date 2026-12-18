"""Niveaux (UC26, avec import) et spécialités (UC27)."""
from __future__ import annotations

from commun.models.compte import CompteAdministrateur
from commun.repositories.referentiel_repository import ReferentielRepository
from app_admin.services.communs import Apercu, ErreurMetier

LONGUEUR_MAX = 40


class ReferentielService:
    def __init__(self, table: str, repository: ReferentielRepository | None = None):
        self._repo = repository or ReferentielRepository(table)
        self.objet = self._repo.objet                    # « niveau » / « spécialité »
        self._article = "le niveau" if table == "niveau" else "la spécialité"

    def lister(self, texte: str = "") -> list[dict]:
        return [dict(r) for r in self._repo.lister(texte.strip())]

    def _valider(self, nom: str | None, sauf_id: int | None = None) -> str:
        nom = " ".join((nom or "").split())
        if not nom:
            raise ErreurMetier(f"Saisissez le nom {'du niveau' if self.objet == 'niveau' else 'de la spécialité'}.")
        if len(nom) > LONGUEUR_MAX:
            raise ErreurMetier(f"Nom trop long ({LONGUEUR_MAX} caractères maximum).")
        if self._repo.trouver_par_nom(nom, sauf_id):
            raise ErreurMetier(f"Le nom « {nom} » est déjà utilisé : choisissez-en un autre.")
        return nom

    def creer(self, acteur: CompteAdministrateur, nom: str) -> str:
        nom = self._valider(nom)
        self._repo.creer(acteur, nom)
        return f"« {nom} » ajouté(e)."

    def modifier(self, acteur: CompteAdministrateur, id_: int, nom: str) -> str:
        nom = self._valider(nom, id_)
        self._repo.renommer(acteur, id_, nom)
        return f"« {nom} » enregistré."

    def supprimer(self, acteur: CompteAdministrateur, id_: int, nom: str) -> str:
        groupes, etudiants = self._repo.utilisations(id_)
        if groupes or etudiants:
            raise ErreurMetier(f"Suppression impossible : {self._article} « {nom} » est associé(e) à {groupes} groupe(s) "
                               f"et {etudiants} étudiant(s). Réaffectez-les d'abord.")
        self._repo.supprimer(acteur, id_)
        return f"« {nom} » supprimé(e)."

    # ---------- import (UC05) : colonne « nom » (ou première colonne) ----------------------------------
    def analyser(self, lignes: list[dict]) -> Apercu:
        apercu, vus = Apercu(), set()
        for n, ligne in enumerate(lignes, start=2):            # ligne 1 = en-têtes
            nom = " ".join((ligne.get("nom") or ligne.get("niveau") or next(iter(ligne.values()), "")).split())
            if not nom:
                apercu.erreurs.append(f"Ligne {n} : nom vide.")
            elif len(nom) > LONGUEUR_MAX:
                apercu.erreurs.append(f"Ligne {n} : nom trop long ({LONGUEUR_MAX} caractères maximum).")
            elif nom.lower() in vus or self._repo.trouver_par_nom(nom):
                apercu.ignorees.append(f"Ligne {n} : « {nom} » existe déjà.")
            else:
                vus.add(nom.lower())
                apercu.valides.append({"nom": nom})
        return apercu

    def importer(self, acteur: CompteAdministrateur, apercu: Apercu) -> str:
        if not apercu.valides:
            return "Aucune ligne à importer."
        n = self._repo.creer_plusieurs(acteur, [v["nom"] for v in apercu.valides])
        return f"{n} ligne(s) importée(s)."

"""UC20 : comptes des étudiants, enseignants et responsables du département.

Mot de passe : à la création (et sur demande), le système génère un mot de passe provisoire affiché une seule
fois à l'administrateur ; seul son hachage est stocké (ES-01).
"""
from __future__ import annotations

import re
import secrets
from typing import Callable

from commun.models.compte import CompteAdministrateur
from commun.repositories.utilisateur_repository import UtilisateurRepository
from commun.utils.securite import hacher_mot_de_passe
from app_admin.services.communs import ErreurMetier, nettoyer, obligatoire

ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"     # sans caractères ambigus (l, 1, O, 0...)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
IDENTIFIANT = re.compile(r"^[A-Za-z0-9._-]{3,40}$")


def mot_de_passe_provisoire(longueur: int = 10) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(longueur))


class UtilisateurService:
    def __init__(self, repository: UtilisateurRepository | None = None, hacher: Callable[[str], str] = hacher_mot_de_passe):
        self._repo = repository or UtilisateurRepository()
        self._hacher = hacher

    # ---------- listes de choix ------------------------------------------------------------------------
    def niveaux(self) -> list[tuple[int, str]]:
        return [(r["id"], r["nom"]) for r in self._repo.niveaux()]

    def specialites(self) -> list[tuple[int, str]]:
        return [(r["id"], r["nom"]) for r in self._repo.specialites()]

    def groupes(self) -> list[tuple[int, str]]:
        return [(r["id"], f"{r['nom']} ({r['niveau']} / {r['specialite']})") for r in self._repo.groupes()]

    def _provisoire(self) -> tuple[str, str]:
        mdp = mot_de_passe_provisoire()
        return mdp, self._hacher(mdp)

    # ---------- étudiants ------------------------------------------------------------------------------
    def lister_etudiants(self, texte="", niveau_id="", specialite_id="", groupe_id="") -> list[dict]:
        return [dict(r) | {"groupes": r["groupes"] or "—", "badge": r["badge"] or "—", "compte": "Oui" if r["a_compte"] else "Non"}
                for r in self._repo.lister_etudiants(texte.strip(), niveau_id, specialite_id, groupe_id)]

    def enregistrer_etudiant(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        v = nettoyer(valeurs)
        obligatoire(v, ("matricule", "Matricule"), ("nom", "Nom"), ("prenom", "Prénom"), ("niveau_id", "Niveau"), ("specialite_id", "Spécialité"))
        if not re.fullmatch(r"[0-9A-Za-z]{1,20}", v["matricule"]):
            raise ErreurMetier("Matricule invalide : chiffres et lettres uniquement (20 au plus), zéros de tête conservés.")
        existant = self._repo.etudiant_par_matricule(v["matricule"], id_)
        if existant:
            raise ErreurMetier(f"Le matricule {v['matricule']} est déjà utilisé"
                               + (" par un étudiant supprimé (historique conservé)." if existant["archive"] else "."))
        v["niveau_id"], v["specialite_id"] = int(v["niveau_id"]), int(v["specialite_id"])
        groupe_id = int(v["groupe_id"]) if v.get("groupe_id") else None
        if groupe_id:
            groupe = next((g for g in self._repo.groupes() if g["id"] == groupe_id), None)
            if groupe is None:
                raise ErreurMetier("Le groupe choisi n'existe plus : rouvrez le formulaire.")
            if (groupe["niveau_id"], groupe["specialite_id"]) != (v["niveau_id"], v["specialite_id"]):
                raise ErreurMetier(f"Le groupe {groupe['nom']} appartient à {groupe['niveau']} / {groupe['specialite']} : "
                                   "choisissez ce niveau et cette spécialité, ou un autre groupe (RG-12).")
        mdp, hache = self._provisoire() if id_ is None else (None, None)
        self._repo.enregistrer_etudiant(acteur, id_, v, groupe_id, hache)
        nom = f"{v['prenom']} {v['nom']}"
        if mdp:
            return f"Étudiant {nom} créé.\n\nEspace étudiant — identifiant : {v['matricule']}\nMot de passe provisoire : {mdp}"
        return f"Étudiant {nom} enregistré."

    def supprimer_etudiant(self, acteur: CompteAdministrateur, id_: int, libelle: str) -> str:
        archive = self._repo.supprimer_etudiant(acteur, id_)
        return (f"Étudiant {libelle} supprimé. Ses présences passées sont conservées ; son badge est désactivé." if archive
                else f"Étudiant {libelle} supprimé.")

    def nouveau_mot_de_passe_etudiant(self, acteur: CompteAdministrateur, id_: int, matricule: str) -> str:
        mdp, hache = self._provisoire()
        self._repo.changer_mot_de_passe_etudiant(acteur, id_, hache)
        return f"Nouveau mot de passe provisoire de l'étudiant {matricule} : {mdp}"

    # ---------- enseignants ------------------------------------------------------------------------------
    def lister_enseignants(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"badge": r["badge"] or "—"} for r in self._repo.lister_enseignants(texte.strip())]

    def enregistrer_enseignant(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        v = nettoyer(valeurs)
        obligatoire(v, ("nom", "Nom"), ("prenom", "Prénom"), ("email", "E-mail"), ("username", "Nom d'utilisateur"))
        v["email"], v["username"] = v["email"].lower(), v["username"].lower()      # stockés en minuscules (schéma)
        if not EMAIL.match(v["email"]):
            raise ErreurMetier("Adresse e-mail invalide (ex. nom@univ-mosta.dz).")
        if not IDENTIFIANT.match(v["username"]):
            raise ErreurMetier("Nom d'utilisateur invalide : 3 à 40 caractères, lettres, chiffres, point, tiret ou soulignement.")
        doublon = self._repo.enseignant_existant(v["email"], v["username"], id_)
        if doublon:
            champ = "L'adresse e-mail" if doublon["email"] == v["email"] else "Le nom d'utilisateur"
            raise ErreurMetier(f"{champ} est déjà utilisé(e) par un autre enseignant (éventuellement supprimé) : choisissez-en un autre.")
        mdp, hache = self._provisoire() if id_ is None else (None, None)
        self._repo.enregistrer_enseignant(acteur, id_, v, hache)
        if mdp:
            return f"Enseignant {v['prenom']} {v['nom']} créé.\n\nIdentifiant : {v['username']}\nMot de passe provisoire : {mdp}"
        return f"Enseignant {v['prenom']} {v['nom']} enregistré."

    def supprimer_enseignant(self, acteur: CompteAdministrateur, id_: int, libelle: str) -> str:
        archive = self._repo.supprimer_enseignant(acteur, id_)
        return (f"Enseignant {libelle} supprimé : il ne peut plus se connecter et son badge est désactivé. Ses séances sont conservées "
                "dans l'emploi du temps et doivent être réattribuées par le responsable." if archive else f"Enseignant {libelle} supprimé.")

    # ---------- responsables -----------------------------------------------------------------------------
    def lister_responsables(self, texte: str = "") -> list[dict]:
        return [dict(r) for r in self._repo.lister_responsables(texte.strip())]

    def enregistrer_responsable(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        v = nettoyer(valeurs)
        obligatoire(v, ("username", "Nom d'utilisateur"))
        if not IDENTIFIANT.match(v["username"]):
            raise ErreurMetier("Nom d'utilisateur invalide : 3 à 40 caractères, lettres, chiffres, point, tiret ou soulignement.")
        if v.get("email") and not EMAIL.match(v["email"]):
            raise ErreurMetier("Adresse e-mail invalide (ex. nom@univ-mosta.dz).")
        if self._repo.responsable_par_username(v["username"], id_):
            raise ErreurMetier(f"Le nom d'utilisateur « {v['username']} » est déjà utilisé : choisissez-en un autre.")
        v.setdefault("nom", ""), v.setdefault("prenom", ""), v.setdefault("email", "")
        mdp, hache = self._provisoire() if id_ is None else (None, None)
        self._repo.enregistrer_responsable(acteur, id_, v, hache)
        if mdp:
            return f"Responsable {v['username']} créé.\n\nMot de passe provisoire : {mdp}"
        return f"Responsable {v['username']} enregistré."

    def supprimer_responsable(self, acteur: CompteAdministrateur, id_: int, username: str) -> str:
        self._repo.supprimer_responsable(acteur, id_)
        return f"Responsable {username} supprimé."

    def nouveau_mot_de_passe(self, acteur: CompteAdministrateur, table: str, id_: int, username: str) -> str:
        mdp, hache = self._provisoire()
        self._repo.changer_mot_de_passe(acteur, table, id_, hache)
        return f"Nouveau mot de passe provisoire de {username} : {mdp}"

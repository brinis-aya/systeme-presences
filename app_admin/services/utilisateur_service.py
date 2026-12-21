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

    def _verifier_compte(self, v: dict, id_: int | None) -> None:
        """Identifiant et e-mail uniques tous rôles confondus (utilisateur.login, personne.email), e-mail obligatoire (conflit 14)."""
        v["email"] = v["email"].lower()
        if not EMAIL.match(v["email"]):
            raise ErreurMetier("Adresse e-mail invalide (ex. nom@univ-mosta.dz).")
        doublon = self._repo.existant(v["login"], v["email"], id_)
        if doublon:
            champ = f"L'identifiant « {v['login']} »" if doublon["meme_login"] else f"L'adresse e-mail {v['email']}"
            raise ErreurMetier(f"{champ} est déjà utilisé(e) par un autre compte"
                               + (" supprimé, dont l'historique est conservé" if doublon["statut"] == "SUPPRIME" else "") + " : choisissez-en un(e) autre.")

    # ---------- étudiants ------------------------------------------------------------------------------
    def lister_etudiants(self, texte="", niveau_id="", specialite_id="", groupe_id="") -> list[dict]:
        return [dict(r) | {"niveau": r["niveau"] or "—", "specialite": r["specialite"] or "—", "groupes": r["groupes"] or "—",
                           "email": r["email"] or "", "badge": r["badge"] or "—", "compte": "Oui" if r["a_mot_de_passe"] else "Sans mot de passe"}
                for r in self._repo.lister_etudiants(texte.strip(), niveau_id, specialite_id, groupe_id)]

    def enregistrer_etudiant(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        """Le niveau et la spécialité de l'étudiant sont ceux de son groupe, donc le groupe est obligatoire (RG-12)."""
        v = nettoyer(valeurs)
        obligatoire(v, ("matricule", "Matricule"), ("nom", "Nom"), ("prenom", "Prénom"), ("email", "E-mail"), ("groupe_id", "Groupe"))
        if not re.fullmatch(r"[0-9A-Za-z]{1,20}", v["matricule"]):
            raise ErreurMetier("Matricule invalide : chiffres et lettres uniquement (20 au plus), zéros de tête conservés.")
        self._verifier_compte(v | {"login": v["matricule"]}, id_)
        v["email"] = v["email"].lower()
        groupe_id = int(v["groupe_id"])
        if groupe_id not in {g["id"] for g in self._repo.groupes()}:
            raise ErreurMetier("Le groupe choisi n'existe plus : rouvrez le formulaire.")
        mdp, hache = self._provisoire() if id_ is None else (None, None)
        self._repo.enregistrer_etudiant(acteur, id_, v, groupe_id, hache)
        nom = f"{v['prenom']} {v['nom']}"
        if mdp:
            return f"Étudiant {nom} créé.\n\nEspace étudiant — identifiant : {v['matricule']}\nMot de passe provisoire : {mdp}"
        return f"Étudiant {nom} enregistré."

    # ---------- enseignants et responsables ---------------------------------------------------------------
    def lister_enseignants(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"badge": r["badge"] or "—", "grade": r["grade"] or ""} for r in self._repo.lister_enseignants(texte.strip())]

    def lister_responsables(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"email": r["email"] or ""} for r in self._repo.lister_responsables(texte.strip())]

    def _enregistrer_personnel(self, role: str, enregistrer: Callable, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        v = nettoyer(valeurs)
        obligatoire(v, ("nom", "Nom"), ("prenom", "Prénom"), ("email", "E-mail"), ("username", "Nom d'utilisateur"))
        if not IDENTIFIANT.match(v["username"]):
            raise ErreurMetier("Nom d'utilisateur invalide : 3 à 40 caractères, lettres, chiffres, point, tiret ou soulignement.")
        v["email"] = v["email"].lower()
        self._verifier_compte(v | {"login": v["username"]}, id_)
        mdp, hache = self._provisoire() if id_ is None else (None, None)
        enregistrer(acteur, id_, v, hache)
        if mdp:
            return f"{role} {v['prenom']} {v['nom']} créé.\n\nIdentifiant : {v['username']}\nMot de passe provisoire : {mdp}"
        return f"{role} {v['prenom']} {v['nom']} enregistré."

    def enregistrer_enseignant(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        username = (valeurs.get("username") or "").lower()                      # stocké en minuscules, comme les comptes migrés
        return self._enregistrer_personnel("Enseignant", self._repo.enregistrer_enseignant, acteur, id_, valeurs | {"username": username})

    def enregistrer_responsable(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        return self._enregistrer_personnel("Responsable", self._repo.enregistrer_responsable, acteur, id_, valeurs)

    # ---------- communs aux trois rôles ----------------------------------------------------------------------
    def supprimer(self, acteur: CompteAdministrateur, objet: str, id_: int, libelle: str) -> str:
        """Conflit 6 : rien n'est effacé, le compte est fermé et le badge désactivé."""
        self._repo.supprimer(acteur, objet, id_)
        return f"Compte de {libelle} supprimé : connexion impossible, badge désactivé, historique conservé."

    def nouveau_mot_de_passe(self, acteur: CompteAdministrateur, objet: str, id_: int, username: str) -> str:
        mdp, hache = self._provisoire()
        self._repo.changer_mot_de_passe(acteur, objet, id_, hache)
        return f"Nouveau mot de passe provisoire de {username} : {mdp}"

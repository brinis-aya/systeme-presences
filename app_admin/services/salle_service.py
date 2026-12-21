"""Salles (UC24) et points de contrôle (UC25), y compris la clé d'équipement (ES-06)."""
from __future__ import annotations

import hashlib
import hmac
import secrets

from commun.models.compte import CompteAdministrateur
from commun.models.libelles import TYPES_SALLE
from commun.repositories.salle_repository import SalleRepository
from app_admin.services.communs import ErreurMetier, date_fr, obligatoire


def hacher_cle(cle: str) -> str:
    # clé aléatoire de 192 bits : un SHA-256 simple suffit (pas de dictionnaire possible), et reste rapide à chaque requête
    return hashlib.sha256(cle.encode("utf-8")).hexdigest()


class SalleService:
    def __init__(self, repository: SalleRepository | None = None):
        self._repo = repository or SalleRepository()

    # ---------- salles ------------------------------------------------------------------------------
    def lister_salles(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"type_libelle": TYPES_SALLE[r["type"]], "points": r["points"] or "—",
                           "points_ids": [int(i) for i in (r["points_ids"] or "").split(",") if i]}
                for r in self._repo.lister_salles(texte.strip())]

    def points_disponibles(self, id_salle: int | None = None) -> list[tuple[int, str]]:
        """Points libres ou déjà associés à cette salle : les seuls proposés dans le formulaire."""
        return [(p["id"], p["identifiant"] + ("" if p["actif"] else " (désactivé)")) for p in self._repo.lister_points()
                if p["salle_id"] is None or p["salle_id"] == id_salle]

    def enregistrer_salle(self, acteur: CompteAdministrateur, id_salle: int | None, nom: str, type_: str, points: list[int]) -> str:
        obligatoire({"nom": nom, "type": type_}, ("nom", "Nom"), ("type", "Type"))
        nom = " ".join(nom.split())
        if type_ not in TYPES_SALLE:
            raise ErreurMetier("Type de salle inconnu : choisissez Amphithéâtre, TD ou TP.")
        if self._repo.salle_par_nom(nom, id_salle):
            raise ErreurMetier(f"Le nom de salle « {nom} » est déjà utilisé : choisissez-en un autre.")
        for id_point in points:
            p = self._repo.point(id_point)
            if p is None:
                raise ErreurMetier("Un point de contrôle sélectionné n'existe plus : rouvrez le formulaire.")
            if p["salle_id"] not in (None, id_salle):
                raise ErreurMetier(f"Le point de contrôle « {p['identifiant']} » est déjà associé à une autre salle : "
                                   "retirez-le d'abord de cette salle.")
        self._repo.enregistrer_salle(acteur, id_salle, nom, type_, list(points))
        return f"Salle « {nom} » enregistrée."

    def supprimer_salle(self, acteur: CompteAdministrateur, id_salle: int, nom: str) -> str:
        seances = self._repo.seances_de_la_salle(id_salle)
        if seances:
            detail = "; ".join(f"{date_fr(s['date'])} {s['heure_debut']}-{s['heure_fin']} {s['matiere']} ({s['groupe']})" for s in seances[:5])
            plus = f" et {len(seances) - 5} autre(s)" if len(seances) > 5 else ""
            raise ErreurMetier(f"Suppression impossible : la salle « {nom} » est utilisée dans l'emploi du temps "
                               f"({len(seances)} séance(s) : {detail}{plus}). Le responsable doit d'abord déplacer ces séances.")
        passages = self._repo.passages(salle=id_salle)
        if passages:
            raise ErreurMetier(f"Suppression impossible : la salle « {nom} » figure dans le journal des accès ({passages} passage(s)), "
                               "qui ne peut pas être modifié. Renommez-la si elle change d'usage.")
        self._repo.supprimer_salle(acteur, id_salle)
        return f"Salle « {nom} » supprimée."

    # ---------- points de contrôle -----------------------------------------------------------------
    def lister_points(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"salle": r["salle"] or "—", "etat": "Actif" if r["actif"] else "Désactivé"}
                for r in self._repo.lister_points(texte.strip())]

    def _identifiant(self, identifiant: str, sauf_id: int | None = None) -> str:
        obligatoire({"identifiant": identifiant}, ("identifiant", "Identifiant"))
        identifiant = identifiant.strip().upper()
        if " " in identifiant or len(identifiant) > 40:
            raise ErreurMetier("Identifiant invalide : 40 caractères maximum, sans espace (ex. PC-A101-1).")
        if self._repo.point_par_identifiant(identifiant, sauf_id):
            raise ErreurMetier(f"L'identifiant « {identifiant} » est déjà utilisé : choisissez-en un autre.")
        return identifiant

    def creer_point(self, acteur: CompteAdministrateur, identifiant: str, description: str = "") -> tuple[str, str]:
        """Retourne (message, clé). La clé n'est affichée qu'une fois : seule son empreinte est stockée."""
        identifiant = self._identifiant(identifiant)
        cle = secrets.token_urlsafe(24)
        self._repo.creer_point(acteur, identifiant, (description or "").strip(), hacher_cle(cle))
        return f"Point de contrôle « {identifiant} » enregistré.", cle

    def modifier_point(self, acteur: CompteAdministrateur, id_point: int, identifiant: str, description: str = "") -> str:
        identifiant = self._identifiant(identifiant, id_point)
        self._repo.modifier_point(acteur, id_point, identifiant, (description or "").strip())
        return f"Point de contrôle « {identifiant} » enregistré."

    def changer_etat_point(self, acteur: CompteAdministrateur, id_point: int, actif: bool) -> str:
        self._repo.changer_etat_point(acteur, id_point, actif)
        return "Point de contrôle activé." if actif else "Point de contrôle désactivé : il ne peut plus autoriser d'accès."

    def nouvelle_cle(self, acteur: CompteAdministrateur, id_point: int) -> str:
        cle = secrets.token_urlsafe(24)
        self._repo.changer_cle_point(acteur, id_point, hacher_cle(cle))
        return cle

    def supprimer_point(self, acteur: CompteAdministrateur, id_point: int, identifiant: str) -> str:
        p = self._repo.point(id_point)
        if p is not None and p["salle_id"] is not None:
            raise ErreurMetier(f"Suppression impossible : le point « {identifiant} » est associé à une salle. "
                               "Retirez-le d'abord de la salle (page Salles).")
        passages = self._repo.passages(point=id_point)
        if passages:
            raise ErreurMetier(f"Suppression impossible : le point « {identifiant} » figure dans le journal des accès ({passages} passage(s)), "
                               "qui ne peut pas être modifié. Désactivez-le.")
        self._repo.supprimer_point(acteur, id_point)
        return f"Point de contrôle « {identifiant} » supprimé."

    def verifier_point(self, identifiant: str, cle: str) -> bool:
        """ES-06, pour le serveur local : vrai seulement pour un point enregistré, actif, avec la bonne clé."""
        p = self._repo.point_par_identifiant((identifiant or "").strip())
        return bool(p and p["actif"] and cle and hmac.compare_digest(p["cle_hash"], hacher_cle(cle)))

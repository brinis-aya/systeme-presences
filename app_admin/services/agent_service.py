"""UC21 : agents de service (sans compte), import CSV/Excel ; UC22 / UC23 : badges RFID."""
from __future__ import annotations

import re

from commun.models.compte import CompteAdministrateur
from commun.repositories.agent_repository import AgentRepository
from app_admin.services.communs import Apercu, ErreurMetier, nettoyer, obligatoire

TYPES = {"etudiant": "Étudiant", "enseignant": "Enseignant", "agent": "Agent de service"}
TELEPHONE = re.compile(r"^[0-9+ .]{6,20}$")


def normaliser_uid(uid: str | None) -> str:
    """UID lu ou saisi : séparateurs retirés, hexadécimal en majuscules (« 04:a2-1B » -> « 04A21B »)."""
    return re.sub(r"[\s:\-]", "", uid or "").upper()


def verifier_uid(uid: str) -> str:
    uid = normaliser_uid(uid)
    if not re.fullmatch(r"[0-9A-F]{4,32}", uid):
        raise ErreurMetier("UID invalide : 4 à 32 caractères hexadécimaux (0-9, A-F), tel que lu par le lecteur RFID.")
    return uid


class AgentService:
    def __init__(self, repository: AgentRepository | None = None):
        self._repo = repository or AgentRepository()

    # ---------- agents (UC21) --------------------------------------------------------------------------
    def lister_agents(self, texte: str = "") -> list[dict]:
        return [dict(r) | {"badge": r["badge"] or "—", "telephone": r["telephone"] or "", "fonction": r["fonction"] or ""}
                for r in self._repo.lister_agents(texte.strip())]

    def _valider_agent(self, valeurs: dict, id_: int | None = None) -> dict:
        v = nettoyer(valeurs)
        obligatoire(v, ("nom", "Nom"), ("prenom", "Prénom"))
        if v.get("telephone") and not TELEPHONE.match(v["telephone"]):
            raise ErreurMetier("Téléphone invalide : chiffres, espaces, points ou « + » (6 à 20 caractères).")
        if self._repo.agent_existant(v["nom"], v["prenom"], v.get("telephone") or "", id_):
            raise ErreurMetier(f"L'agent {v['prenom']} {v['nom']} est déjà enregistré.")
        return v

    def enregistrer_agent(self, acteur: CompteAdministrateur, id_: int | None, valeurs: dict) -> str:
        v = self._valider_agent(valeurs, id_)
        self._repo.enregistrer_agent(acteur, id_, v)
        return f"Agent {v['prenom']} {v['nom']} enregistré." + (" Associez-lui un badge depuis la page Badges." if id_ is None else "")

    def supprimer_agent(self, acteur: CompteAdministrateur, id_: int, libelle: str) -> str:
        if not self._repo.supprimer_agent(acteur, id_):
            raise ErreurMetier("L'agent sélectionné n'existe plus. La liste a été actualisée.")       # UC21 A2
        return f"Agent {libelle} supprimé. Ses passages restent dans le journal des accès."

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        """Colonnes : nom, prenom (obligatoires), telephone, fonction, uid (facultatives). Doublon = même nom, prénom et téléphone."""
        apercu, vus, uids = Apercu(), set(), set()
        for n, brut in enumerate(lignes, start=2):
            v = {k: (brut.get(k) or "").strip() for k in ("nom", "prenom", "telephone", "fonction")}
            v["uid"] = normaliser_uid(brut.get("uid") or brut.get("badge"))
            cle = (v["nom"].lower(), v["prenom"].lower(), v["telephone"])
            if cle in vus:
                apercu.ignorees.append(f"Ligne {n} : {v['prenom']} {v['nom']} apparaît deux fois dans le fichier.")
                continue
            try:
                if self._repo.agent_existant(v["nom"], v["prenom"], v["telephone"]) and v["nom"] and v["prenom"]:
                    apercu.ignorees.append(f"Ligne {n} : {v['prenom']} {v['nom']} est déjà enregistré.")
                    continue
                self._valider_agent(v)
                if v["uid"]:
                    v["uid"] = verifier_uid(v["uid"])
                    if v["uid"] in uids or self._repo.uid_actif(v["uid"]) or self._repo.uid_declare_perdu(v["uid"]):
                        raise ErreurMetier(f"UID {v['uid']} déjà utilisé ou déclaré perdu.")
                    uids.add(v["uid"])
            except ErreurMetier as e:
                apercu.erreurs.append(f"Ligne {n} : {e}")
                continue
            vus.add(cle)
            apercu.valides.append(v)
        return apercu

    def importer(self, acteur: CompteAdministrateur, apercu: Apercu) -> str:
        if not apercu.valides:
            return "Aucune ligne à importer."
        return f"{self._repo.importer_agents(acteur, apercu.valides)} agent(s) importé(s)."

    # ---------- badges (UC22, UC23) ---------------------------------------------------------------------
    def personnes(self, texte: str = "", type_: str = "", etat: str = "") -> list[dict]:
        return [dict(r) | {"type_libelle": TYPES[r["type"]], "badge": r["badge"] or "Aucun badge actif", "actif": bool(r["badge"]),
                           "associe_le": r["associe_le"] or ""}
                for r in self._repo.personnes(texte.strip(), type_, etat)]

    def associer(self, acteur: CompteAdministrateur, type_: str, id_: int, libelle: str, uid: str) -> str:
        """Associe (ou remplace) le badge actif de la personne. RG-01 : un UID actif = une seule personne."""
        if type_ not in TYPES:
            raise ErreurMetier("Type de personne inconnu.")
        if not (uid or "").strip():
            raise ErreurMetier("Saisissez l'UID du badge (ou présentez-le au lecteur).")
        uid = verifier_uid(uid)
        porteur = self._repo.porteur_du_uid(uid)
        if porteur is not None:
            if (porteur["type"], porteur["id"]) == (type_, id_):
                raise ErreurMetier(f"Ce badge est déjà le badge actif de {libelle}.")
            raise ErreurMetier(f"UID {uid} déjà associé à {porteur['personne']} ({TYPES[porteur['type']].lower()}) : association refusée.")
        if self._repo.uid_actif(uid):
            raise ErreurMetier(f"UID {uid} déjà associé à une autre personne : association refusée.")
        if self._repo.uid_declare_perdu(uid):
            raise ErreurMetier(f"Le badge {uid} a été déclaré perdu : il ne peut pas être réattribué. Utilisez un nouveau badge.")
        self._repo.associer(acteur, type_, id_, uid, libelle)
        return f"Badge {uid} associé à {libelle} et activé."

    def declarer_perdu(self, acteur: CompteAdministrateur, type_: str, id_: int, libelle: str) -> str:
        uid = self._repo.desactiver(acteur, type_, id_, libelle, "perdu")
        if uid is None:
            raise ErreurMetier(f"{libelle} n'a pas de badge actif.")
        return (f"Badge {uid} désactivé : il sera refusé par tous les points de contrôle (« Carte désactivée »). "
                f"Associez maintenant un nouveau badge à {libelle}.")

"""UC28 : consultation des emplois du temps et import d'un fichier (RG-11 : pas de conflit de salle ni d'enseignant)."""
from __future__ import annotations

import re
import unicodedata

from commun.models.compte import CompteAdministrateur
from commun.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from app_admin.services.communs import Apercu, ErreurMetier

JOURS = ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi")       # valeurs autorisées par le schéma
TYPES_ALIAS = {"cours": "COUR", "cour": "COUR", "c": "COUR", "td": "TD", "tp": "TP"}
COLONNES = "jour, heure_debut, heure_fin, matiere, type (Cours/TD/TP), enseignant (identifiant ou e-mail), salle, groupe"


def _cle(texte: str) -> str:
    return unicodedata.normalize("NFKD", (texte or "").strip().lower()).encode("ascii", "ignore").decode()


def lire_heure(texte: str) -> str | None:
    """'8:00', '08h00', '8h', '08:00:00' -> '08:00' ; None si invalide."""
    m = re.fullmatch(r"(\d{1,2})\s*[:hH]\s*(\d{2})?(?::\d{2})?", (texte or "").strip())
    if not m:
        return None
    h, mn = int(m.group(1)), int(m.group(2) or 0)
    return f"{h:02d}:{mn:02d}" if h < 24 and mn < 60 else None


def chevauchent(a: dict, b: dict) -> bool:
    return a["jour"] == b["jour"] and a["heure_debut"] < b["heure_fin"] and b["heure_debut"] < a["heure_fin"]


class EmploiDuTempsService:
    def __init__(self, repository: EmploiDuTempsRepository | None = None):
        self._repo = repository or EmploiDuTempsRepository()

    def choix(self, table: str) -> list[tuple[int, str]]:
        return [(r["id"], r["nom"]) for r in self._repo.choix(table)]

    def lister(self, groupe_id: str = "", enseignant_id: str = "", salle_id: str = "") -> list[dict]:
        return [dict(r) | {"horaire": f"{r['heure_debut']} – {r['heure_fin']}", "groupe": f"{r['groupe']} ({r['niveau']} / {r['specialite']})"}
                for r in self._repo.lister(groupe_id, enseignant_id, salle_id)]

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        ref = self._repo.references()
        par_nom = {t: {_cle(r["nom"]): r for r in ref[t]} for t in ("matiere", "type", "salle", "groupe")}
        enseignants = {}
        for r in ref["enseignant"]:
            enseignants[_cle(r["username"])] = enseignants[_cle(r["email"])] = r
        existantes = [dict(s) for s in ref["seance"]]
        apercu = Apercu()
        for n, brut in enumerate(lignes, start=2):
            try:
                seance, libelle = self._ligne(brut, par_nom, enseignants)
            except ErreurMetier as e:
                apercu.erreurs.append(f"Ligne {n} : {e}")
                continue
            if any(all(seance[k] == s[k] for k in seance) for s in existantes):
                apercu.ignorees.append(f"Ligne {n} : séance déjà présente ({libelle}).")
                continue
            conflit = next((s for s in existantes if chevauchent(seance, s)
                            and (s["salle_id"] == seance["salle_id"] or s["enseignant_id"] == seance["enseignant_id"])), None)
            if conflit:
                objet = "la salle" if conflit["salle_id"] == seance["salle_id"] else "l'enseignant"
                apercu.erreurs.append(f"Ligne {n} : conflit d'emploi du temps — {objet} est déjà occupé(e) le {conflit['jour']} "
                                      f"de {conflit['heure_debut']} à {conflit['heure_fin']} (RG-11).")
                continue
            existantes.append(seance)          # les lignes suivantes du fichier sont vérifiées contre celle-ci aussi
            apercu.valides.append(seance | {"libelle": libelle})
        return apercu

    @staticmethod
    def _ligne(brut: dict, par_nom: dict, enseignants: dict) -> tuple[dict, str]:
        manquants = [c for c in ("jour", "heure_debut", "heure_fin", "matiere", "type", "enseignant", "salle", "groupe") if not (brut.get(c) or "").strip()]
        if manquants:
            raise ErreurMetier("colonne(s) vide(s) ou absente(s) : " + ", ".join(manquants) + f". Colonnes attendues : {COLONNES}.")
        jour = next((j for j in JOURS if _cle(j) == _cle(brut["jour"])), None)
        if jour is None:
            raise ErreurMetier(f"jour « {brut['jour']} » invalide (attendu : {', '.join(JOURS)}).")
        debut, fin = lire_heure(brut["heure_debut"]), lire_heure(brut["heure_fin"])
        if not debut or not fin:
            raise ErreurMetier("heure invalide (format HH:MM, ex. 08:00).")
        if debut >= fin:
            raise ErreurMetier(f"l'heure de début ({debut}) doit précéder l'heure de fin ({fin}).")
        type_ = par_nom["type"].get(_cle(TYPES_ALIAS.get(_cle(brut["type"]), brut["type"])))
        trouves = {"matiere": par_nom["matiere"].get(_cle(brut["matiere"])), "type": type_,
                   "enseignant": enseignants.get(_cle(brut["enseignant"])), "salle": par_nom["salle"].get(_cle(brut["salle"])),
                   "groupe": par_nom["groupe"].get(_cle(brut["groupe"]))}
        inconnus = [f"{c} « {brut[c]} »" for c, r in trouves.items() if r is None]
        if inconnus:
            raise ErreurMetier("inconnu(s) : " + ", ".join(inconnus) + ". Créez-les d'abord ou corrigez le fichier.")
        seance = {"jour": jour, "heure_debut": debut, "heure_fin": fin, "enseignant_id": trouves["enseignant"]["id"],
                  "matiere_id": trouves["matiere"]["id"], "salle_id": trouves["salle"]["id"], "type_id": trouves["type"]["id"],
                  "liste_id": trouves["groupe"]["id"]}
        return seance, f"{jour} {debut}-{fin} {trouves['matiere']['nom']}, {trouves['groupe']['nom']}"

    def importer(self, acteur: CompteAdministrateur, apercu: Apercu) -> str:
        if not apercu.valides:
            return "Aucune séance à importer."
        return f"{self._repo.importer(acteur, apercu.valides)} séance(s) importée(s)."

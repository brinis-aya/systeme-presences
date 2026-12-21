"""UC28 : consultation des emplois du temps et import d'un fichier (RG-11 : pas de conflit de salle ni d'enseignant)."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

from app_responsable.services.tableau_de_bord_service import jour_de
from commun.models.compte import CompteAdministrateur
from commun.models.libelles import ETATS_SEANCE
from commun.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from app_admin.services.communs import Apercu, ErreurMetier, date_fr, lire_date, lire_periode

TYPES = {"cours": "COURS", "cour": "COURS", "c": "COURS", "td": "TD", "tp": "TP"}
COLONNES = ("date (JJ/MM/AAAA), heure_debut, heure_fin, matiere, type (Cours/TD/TP), enseignant (identifiant ou e-mail), salle, "
            "groupe (plusieurs : G1 + G2), jusqu_au (facultatif : la séance est répétée chaque semaine jusqu'à cette date)")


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
    return a["date"] == b["date"] and a["heure_debut"] < b["heure_fin"] and b["heure_debut"] < a["heure_fin"]


class EmploiDuTempsService:
    def __init__(self, repository: EmploiDuTempsRepository | None = None):
        self._repo = repository or EmploiDuTempsRepository()

    def choix(self, table: str) -> list[tuple[int, str]]:
        return [(r["id"], r["nom"]) for r in self._repo.choix(table)]

    def lister(self, groupe_id: str = "", enseignant_id: str = "", salle_id: str = "", du: str = "", au: str = "") -> list[dict]:
        return [dict(r) | {"date": date_fr(r["date"]), "jour": jour_de(date.fromisoformat(r["date"])), "etat": ETATS_SEANCE[r["etat"]],
                           "horaire": f"{r['heure_debut']} – {r['heure_fin']}", "groupe": r["groupe"] or "—"}
                for r in self._repo.lister(groupe_id, enseignant_id, salle_id, *lire_periode(du, au))]

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        ref = self._repo.references()
        par_nom = {t: {_cle(r["nom"]): r for r in ref[t]} for t in ("matiere", "salle", "groupe")}
        enseignants = {}
        for r in ref["enseignant"]:
            enseignants[_cle(r["username"])] = r
            if r["email"]:
                enseignants[_cle(r["email"])] = r
        existantes = [dict(s) | {"groupes": {int(g) for g in (s["groupes"] or "").split(",") if g}} for s in ref["seance"]]
        apercu = Apercu()
        for n, brut in enumerate(lignes, start=2):
            try:
                seances = self._ligne(brut, par_nom, enseignants)
            except ErreurMetier as e:
                apercu.erreurs.append(f"Ligne {n} : {e}")
                continue
            for seance, libelle in seances:
                if any(all(seance[k] == s[k] for k in seance) for s in existantes):
                    apercu.ignorees.append(f"Ligne {n} : séance déjà présente ({libelle}).")
                    continue
                conflit = next((s for s in existantes if chevauchent(seance, s)
                                and (s["salle_id"] == seance["salle_id"] or s["enseignant_id"] == seance["enseignant_id"])), None)
                if conflit:
                    objet = "la salle" if conflit["salle_id"] == seance["salle_id"] else "l'enseignant"
                    apercu.erreurs.append(f"Ligne {n} : conflit d'emploi du temps — {objet} est déjà occupé(e) le {date_fr(conflit['date'])} "
                                          f"de {conflit['heure_debut']} à {conflit['heure_fin']} (RG-11).")
                    continue
                existantes.append(seance)          # les séances suivantes du fichier sont vérifiées contre celle-ci aussi
                apercu.valides.append(seance | {"libelle": libelle})
        return apercu

    @staticmethod
    def _ligne(brut: dict, par_nom: dict, enseignants: dict) -> list[tuple[dict, str]]:
        """Séances (et leur libellé) décrites par la ligne : une, ou une par semaine si « jusqu_au » est rempli."""
        manquants = [c for c in ("date", "heure_debut", "heure_fin", "matiere", "type", "enseignant", "salle", "groupe") if not (brut.get(c) or "").strip()]
        if manquants:
            raise ErreurMetier("colonne(s) vide(s) ou absente(s) : " + ", ".join(manquants) + f". Colonnes attendues : {COLONNES}.")
        premiere = date.fromisoformat(lire_date(brut["date"], f"date « {brut['date']} »"))
        derniere = date.fromisoformat(lire_date(brut.get("jusqu_au") or "", "jusqu_au") or premiere.isoformat())
        if not premiere <= derniere <= premiere + timedelta(days=366):
            raise ErreurMetier("« jusqu_au » doit suivre la date de la séance, d'un an au plus.")
        debut, fin = lire_heure(brut["heure_debut"]), lire_heure(brut["heure_fin"])
        if not debut or not fin:
            raise ErreurMetier("heure invalide (format HH:MM, ex. 08:00).")
        if debut >= fin:
            raise ErreurMetier(f"l'heure de début ({debut}) doit précéder l'heure de fin ({fin}).")
        type_ = TYPES.get(_cle(brut["type"]))
        if type_ is None:
            raise ErreurMetier(f"type « {brut['type']} » invalide (attendu : Cours, TD ou TP).")
        trouves = {"matiere": par_nom["matiere"].get(_cle(brut["matiere"])), "enseignant": enseignants.get(_cle(brut["enseignant"])),
                   "salle": par_nom["salle"].get(_cle(brut["salle"]))}
        groupes = {g.strip(): par_nom["groupe"].get(_cle(g)) for g in brut["groupe"].split("+") if g.strip()}
        inconnus = [f"{c} « {brut[c]} »" for c, r in trouves.items() if r is None] + [f"groupe « {g} »" for g, r in groupes.items() if r is None]
        if inconnus or not groupes:
            raise ErreurMetier("inconnu(s) : " + (", ".join(inconnus) or "groupe") + ". Créez-les d'abord ou corrigez le fichier.")
        seance = {"heure_debut": debut, "heure_fin": fin, "type": type_, "enseignant_id": trouves["enseignant"]["id"],
                  "matiere_id": trouves["matiere"]["id"], "salle_id": trouves["salle"]["id"], "groupes": {g["id"] for g in groupes.values()}}
        dates = [(premiere + timedelta(weeks=n)).isoformat() for n in range((derniere - premiere).days // 7 + 1)]
        noms = ", ".join(g["nom"] for g in groupes.values())
        return [(seance | {"date": d}, f"{date_fr(d)} {debut}-{fin} {trouves['matiere']['nom']}, {noms}") for d in dates]

    def importer(self, acteur: CompteAdministrateur, apercu: Apercu) -> str:
        if not apercu.valides:
            return "Aucune séance à importer."
        return f"{self._repo.importer(acteur, apercu.valides)} séance(s) importée(s)."

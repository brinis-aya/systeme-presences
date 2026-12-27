"""Emploi du temps du Responsable : validation d'une séance, contrôle des conflits, imports.

Règles reprises de la version TypeScript de référence : deux séances se chevauchent si même jour et
heure_debut < heure_fin de l'autre. Conflit de salle, puis d'enseignant, puis de groupe (ordre du message).
"""
from __future__ import annotations

import re

from app_responsable.services.tableau_de_bord_service import JOURS_DE_COURS
from commun.metier import Apercu, ErreurMetier, obligatoire
from commun.models.compte import CompteResponsable
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.texte import cle_comparaison, entier

HEURE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
ALIAS_TYPES = {"cours": "COUR", "cour": "COUR", "c": "COUR", "td": "TD", "tp": "TP"}
CHAMPS_OBLIGATOIRES = (("jour", "Jour"), ("heure_debut", "Heure de début"), ("heure_fin", "Heure de fin"),
                       ("enseignant_id", "Enseignant"), ("matiere_id", "Matière"), ("salle_id", "Salle"),
                       ("type_id", "Type"), ("liste_id", "Groupe"))


def normaliser_heure(brut: str) -> str | None:
    """« 8:00 », « 8h00 » ou « 08:00 » -> « 08:00 » ; None si invalide."""
    m = re.match(r"^(\d{1,2})\s*[:hH]\s*(\d{2})?$", brut.strip())
    if not m:
        return None
    heure, minute = int(m.group(1)), int(m.group(2) or 0)
    if heure > 23 or minute > 59:
        return None
    return f"{heure:02d}:{minute:02d}"


def _chevauchent(a: dict, b: dict) -> bool:
    return a["jour"] == b["jour"] and a["heure_debut"] < b["heure_fin"] and b["heure_debut"] < a["heure_fin"]


def _resume(candidat: dict, matiere: str) -> str:
    return f"{matiere} ({candidat['jour']} {candidat['heure_debut']}-{candidat['heure_fin']})"


class SeancesService:
    def __init__(self, repo: PedagogieRepository | None = None):
        self._repo = repo or PedagogieRepository()

    def lister(self, filtres: dict) -> list[dict]:
        return [dict(r) for r in self._repo.lister_seances(
            groupe_id=entier(filtres.get("groupe")), enseignant_id=entier(filtres.get("enseignant")),
            salle_id=entier(filtres.get("salle")), matiere_id=entier(filtres.get("matiere")),
            niveau_id=entier(filtres.get("niveau")))]

    def conflits_existants(self) -> list[str]:
        """Conflits déjà présents dans la base (indicateur pour le responsable, ne bloque rien)."""
        seances = [dict(r) for r in self._repo.lister_seances()]
        messages = []
        for i, a in enumerate(seances):
            for b in seances[i + 1:]:
                if not _chevauchent(a, b):
                    continue
                plage = f"{a['jour']} {a['heure_debut']}–{a['heure_fin']}"
                if a["salle_id"] == b["salle_id"]:
                    messages.append(f"Salle « {a['salle']} » : {a['matiere']} et {b['matiere']} ({plage})")
                elif a["enseignant_id"] == b["enseignant_id"]:
                    messages.append(f"{a['enseignant']} : {a['matiere']} et {b['matiere']} ({plage})")
                elif a["liste_id"] == b["liste_id"]:
                    messages.append(f"Groupe « {a['groupe']} » : {a['matiere']} et {b['matiere']} ({plage})")
        return messages

    def seances_en_conflit(self) -> set[int]:
        """Identifiants des séances qui se chevauchent avec une autre (salle, enseignant ou groupe)."""
        seances = [dict(r) for r in self._repo.lister_seances()]
        ids: set[int] = set()
        for i, a in enumerate(seances):
            for b in seances[i + 1:]:
                if _chevauchent(a, b) and (a["salle_id"] == b["salle_id"] or a["enseignant_id"] == b["enseignant_id"]
                                           or a["liste_id"] == b["liste_id"]):
                    ids.update((a["id"], b["id"]))
        return ids

    @staticmethod
    def _conflit(candidat: dict, existantes: list[dict], exclure_id: int | None = None) -> str | None:
        for ex in existantes:
            if exclure_id is not None and ex.get("id") == exclure_id:
                continue
            if not _chevauchent(candidat, ex):
                continue
            plage = f"{ex['jour']} {ex['heure_debut']}–{ex['heure_fin']}"
            if ex["salle_id"] == candidat["salle_id"]:
                return f"Conflit de salle : la salle « {ex['salle']} » est déjà occupée ({ex['matiere']}, {plage})."
            if ex["enseignant_id"] == candidat["enseignant_id"]:
                return f"Conflit d'enseignant : {ex['enseignant']} enseigne déjà ({ex['matiere']}, {plage})."
            if ex["liste_id"] == candidat["liste_id"]:
                return f"Conflit de groupe : le groupe « {ex['groupe']} » a déjà séance ({ex['matiere']}, {plage})."
        return None

    def _candidat(self, valeurs: dict) -> dict:
        obligatoire(valeurs, *CHAMPS_OBLIGATOIRES)
        jour = str(valeurs["jour"]).strip()
        if jour not in JOURS_DE_COURS:
            raise ErreurMetier("Jour invalide : choisissez un jour de la semaine de cours.")
        debut, fin = str(valeurs["heure_debut"]).strip(), str(valeurs["heure_fin"]).strip()
        if not (HEURE.match(debut) and HEURE.match(fin)) or debut >= fin:
            raise ErreurMetier("Créneau horaire invalide : l'heure de début doit précéder l'heure de fin (format HH:MM).")
        ids = {cle: entier(valeurs[cle]) for cle in ("enseignant_id", "matiere_id", "salle_id", "type_id", "liste_id")}
        if None in ids.values():
            raise ErreurMetier("Une des références de la séance est invalide.")
        return {"jour": jour, "heure_debut": debut, "heure_fin": fin, **ids}

    def _verifier(self, candidat: dict, exclure_id: int | None = None) -> None:
        conflit = self._conflit(candidat, [dict(r) for r in self._repo.lister_seances()], exclure_id)
        if conflit:
            raise ErreurMetier(conflit)

    def _nom_matiere(self, matiere_id: int) -> str:
        matiere = self._repo.matiere(matiere_id)
        if matiere is None:
            raise ErreurMetier("Matière introuvable.")
        return matiere["nom"]

    def creer(self, acteur: CompteResponsable, valeurs: dict) -> str:
        candidat = self._candidat(valeurs)
        self._verifier(candidat)
        self._repo.creer_seance(acteur, candidat, _resume(candidat, self._nom_matiere(candidat["matiere_id"])))
        return "Séance ajoutée à l'emploi du temps."

    def modifier(self, acteur: CompteResponsable, ligne: dict, valeurs: dict) -> str:
        id_ = int(ligne["id"])
        if self._repo.seance(id_) is None:
            raise ErreurMetier("Séance introuvable.")
        candidat = self._candidat(valeurs)
        self._verifier(candidat, exclure_id=id_)
        self._repo.modifier_seance(acteur, id_, candidat, _resume(candidat, self._nom_matiere(candidat["matiere_id"])))
        return "Séance modifiée avec succès."

    def supprimer(self, acteur: CompteResponsable, ligne: dict) -> str:
        resume = f"{ligne['matiere']} ({ligne['jour']} {ligne['heure_debut']}-{ligne['heure_fin']})"
        self._repo.supprimer_seance(acteur, int(ligne["id"]), resume)
        return "Séance supprimée."

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        refs = self._repo.references_import()
        matieres = {cle_comparaison(r["nom"]): r for r in refs["matiere"]}
        types = {cle_comparaison(r["valeur"]): r["id"] for r in refs["type"]}
        enseignants = {}
        for r in refs["enseignant"]:
            for cle in (r["username"], r["email"], r["nom"]):
                enseignants[cle_comparaison(cle)] = r
        salles = {cle_comparaison(r["nom"]): r for r in refs["salle"]}
        groupes = {cle_comparaison(r["nom"]): r for r in refs["groupe"]}

        apercu = Apercu()
        existantes = [dict(r) for r in self._repo.lister_seances()]
        for numero, brut in enumerate(lignes, start=2):
            jour = next((j for j in JOURS_DE_COURS if cle_comparaison(j) == cle_comparaison(brut.get("jour"))), None)
            debut = normaliser_heure(str(brut.get("heure_debut") or ""))
            fin = normaliser_heure(str(brut.get("heure_fin") or ""))
            type_brut = str(brut.get("type") or "").strip()
            type_valeur = ALIAS_TYPES.get(cle_comparaison(type_brut), type_brut.upper())
            enseignant = enseignants.get(cle_comparaison(brut.get("enseignant")))
            matiere = matieres.get(cle_comparaison(brut.get("matiere")))
            salle = salles.get(cle_comparaison(brut.get("salle")))
            groupe = groupes.get(cle_comparaison(brut.get("groupe")))
            type_id = types.get(cle_comparaison(type_valeur))
            if not all([jour, debut, fin, enseignant, matiere, salle, groupe, type_id]):
                apercu.erreurs.append(f"Ligne {numero} : référence manquante ou invalide.")
                continue
            if debut >= fin:
                apercu.erreurs.append(f"Ligne {numero} : heure de début ({debut}) >= heure de fin ({fin}).")
                continue
            candidat = {"jour": jour, "heure_debut": debut, "heure_fin": fin, "enseignant_id": enseignant["id"],
                        "matiere_id": matiere["id"], "salle_id": salle["id"], "type_id": type_id, "liste_id": groupe["id"]}
            conflit = self._conflit(candidat, existantes)
            if conflit:
                apercu.erreurs.append(f"Ligne {numero} : {conflit}")
                continue
            apercu.valides.append(candidat)
            existantes.append({**candidat, "id": None, "matiere": matiere["nom"], "salle": salle["nom"],
                               "enseignant": enseignant["nom"], "groupe": groupe["nom"]})
        return apercu

    def importer(self, acteur: CompteResponsable, apercu: Apercu) -> str:
        if apercu.valides:
            self._repo.importer_seances(acteur, apercu.valides)
        return f"{len(apercu.valides)} séance(s) importée(s)."

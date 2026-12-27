"""Emploi du temps du Responsable (EF-23, UC14) : séances datées, conflits (RG-11), import."""
from __future__ import annotations

from datetime import date, datetime, timedelta

from app_admin.services.communs import ErreurMetier as ErreurFormat, date_fr, lire_date
from app_admin.services.emploi_du_temps_service import EmploiDuTempsService, lire_heure
from app_responsable.services.tableau_de_bord_service import jour_de, maintenant
from commun.metier import Apercu, ErreurMetier, obligatoire
from commun.models.compte import CompteResponsable
from commun.repositories.seances_repository import SeancesRepository
from commun.utils.texte import entier

TYPES = (("COURS", "Cours"), ("TD", "TD"), ("TP", "TP"))
ETATS = {"PLANIFIEE": "Planifiée", "OUVERTE": "Ouverte", "ENSEIGNANT_ABSENT": "Enseignant absent", "TERMINEE": "Terminée"}
VENDREDI = 4


def debut_semaine(jour: date) -> date:
    """Le dimanche de la semaine du jour donné."""
    return jour - timedelta(days=(jour.weekday() + 1) % 7)


def modifiable(s: dict) -> bool:
    """Seule une séance planifiée, à venir et sans aucune trace peut être modifiée ou supprimée."""
    return (s["etat"] == "PLANIFIEE" and not s["utilisee"]
            and f"{s['date']} {s['heure_debut']}" > maintenant().strftime("%Y-%m-%d %H:%M"))


def _ids(texte: str | None) -> set[int]:
    return {int(x) for x in (texte or "").split(",") if x}


def _conflit(a: dict, b: dict) -> str | None:
    if not (a["date"] == b["date"] and a["heure_debut"] < b["heure_fin"] and b["heure_debut"] < a["heure_fin"]):
        return None
    if a["salle_id"] == b["salle_id"]:
        return "la salle"
    if a["enseignant_id"] == b["enseignant_id"]:
        return "l'enseignant"
    if a["groupes"] & b["groupes"]:
        return "le groupe"
    return None


def _message(objet: str, autre: dict) -> str:
    return (f"Conflit : {objet} a déjà une séance le {date_fr(autre['date'])} "
            f"de {autre['heure_debut']} à {autre['heure_fin']} (RG-11).")


class SeancesService:
    def __init__(self, repo: SeancesRepository | None = None):
        self._repo = repo or SeancesRepository()

    def choix(self, quoi: str) -> list[tuple[str, str]]:
        return [(str(r["id"]), r["nom"]) for r in self._repo.choix(quoi)]

    def _existantes(self, debut: str, fin: str) -> list[dict]:
        return [dict(r) | {"groupes": _ids(r["groupes_ids"])} for r in self._repo.entre(debut, fin)]

    def lister(self, dimanche: date, filtres: dict) -> list[dict]:
        groupe, enseignant, salle = (entier(filtres.get(c)) for c in ("groupe", "enseignant", "salle"))
        lignes = []
        for s in self._existantes(dimanche.isoformat(), (dimanche + timedelta(days=6)).isoformat()):
            if (groupe and groupe not in s["groupes"]) or (enseignant and enseignant != s["enseignant_id"]) \
                    or (salle and salle != s["salle_id"]):
                continue
            # les clés date_saisie, groupes_choisis, type_code... pré-remplissent le formulaire
            lignes.append(s | {"jour": jour_de(date.fromisoformat(s["date"])), "date_fr": date_fr(s["date"]),
                               "date_saisie": date_fr(s["date"]), "groupes_choisis": sorted(s["groupes"]),
                               "type_libelle": dict(TYPES)[s["type"]], "etat_libelle": ETATS[s["etat"]],
                               "modifiable": modifiable(s)})
        return lignes

    def _candidat(self, v: dict) -> dict:
        obligatoire(v, ("date_saisie", "Date"), ("heure_debut", "Heure de début"), ("heure_fin", "Heure de fin"),
                    ("matiere_id", "Matière"), ("type", "Type"), ("enseignant_id", "Enseignant"), ("salle_id", "Salle"))
        if not v.get("groupes_choisis"):
            raise ErreurMetier("Champ(s) obligatoire(s) manquant(s) : au moins un groupe.")
        try:
            jour = date.fromisoformat(lire_date(v["date_saisie"], "Date"))
        except ErreurFormat as e:
            raise ErreurMetier(str(e)) from None
        debut, fin = lire_heure(v["heure_debut"]), lire_heure(v["heure_fin"])
        if not debut or not fin or debut >= fin:
            raise ErreurMetier("Créneau invalide : format HH:MM, et le début doit précéder la fin.")
        if jour.weekday() == VENDREDI:
            raise ErreurMetier("Aucune séance ne peut être programmée le vendredi.")
        if datetime.fromisoformat(f"{jour.isoformat()} {debut}") <= maintenant():
            raise ErreurMetier("La séance doit être dans le futur.")
        return {"date": jour.isoformat(), "heure_debut": debut, "heure_fin": fin, "type": v["type"],
                "matiere_id": int(v["matiere_id"]), "enseignant_id": int(v["enseignant_id"]),
                "salle_id": int(v["salle_id"]), "groupes": {int(g) for g in v["groupes_choisis"]}}

    def _enregistrer(self, acteur: CompteResponsable, valeurs: dict, id_: int | None) -> str:
        s = self._candidat(valeurs)
        for autre in self._existantes(s["date"], s["date"]):
            objet = autre["id"] != id_ and _conflit(s, autre)
            if objet:
                raise ErreurMetier(_message(objet, autre))
        self._repo.enregistrer(acteur, s, id_, f"{date_fr(s['date'])} {s['heure_debut']}-{s['heure_fin']}")
        return "Séance enregistrée."

    def creer(self, acteur: CompteResponsable, valeurs: dict) -> str:
        return self._enregistrer(acteur, valeurs, None)

    def _verrou(self, id_: int) -> None:
        s = self._repo.seance(id_)
        if s is None:
            raise ErreurMetier("Séance introuvable.")
        if not modifiable(dict(s)):
            raise ErreurMetier("Cette séance a commencé ou possède déjà des enregistrements : elle ne peut plus être changée.")

    def modifier(self, acteur: CompteResponsable, ligne: dict, valeurs: dict) -> str:
        self._verrou(ligne["id"])
        return self._enregistrer(acteur, valeurs, ligne["id"])

    def supprimer(self, acteur: CompteResponsable, ligne: dict) -> str:
        self._verrou(ligne["id"])
        self._repo.supprimer(acteur, ligne["id"], f"{ligne['date_fr']} {ligne['heure_debut']} {ligne['matiere']}")
        return "Séance supprimée."

    def analyser_import(self, lignes: list[dict]) -> Apercu:
        """Lecture du fichier comme dans l'administration, plus : conflit de groupe, vendredi et date passée."""
        lu = EmploiDuTempsService().analyser_import(lignes)
        apercu = Apercu(erreurs=list(lu.erreurs), ignorees=list(lu.ignorees))
        acceptees: list[dict] = []
        limite = maintenant().strftime("%Y-%m-%d %H:%M")
        for s in lu.valides:
            objet, autre = next(((o, x) for x in self._existantes(s["date"], s["date"]) + acceptees
                                 if (o := _conflit(s, x))), (None, None))
            if date.fromisoformat(s["date"]).weekday() == VENDREDI:
                apercu.erreurs.append(f"{s['libelle']} : séance un vendredi.")
            elif f"{s['date']} {s['heure_debut']}" <= limite:
                apercu.erreurs.append(f"{s['libelle']} : séance dans le passé.")
            elif objet:
                apercu.erreurs.append(f"{s['libelle']} : {_message(objet, autre)}")
            else:
                acceptees.append(s)
        apercu.valides = acceptees
        return apercu

    def importer(self, acteur: CompteResponsable, apercu: Apercu) -> str:
        for s in apercu.valides:
            self._repo.enregistrer(acteur, s, None, f"import {s['libelle']}")
        return f"{len(apercu.valides)} séance(s) importée(s)."

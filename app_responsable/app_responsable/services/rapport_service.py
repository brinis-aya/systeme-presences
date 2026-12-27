"""Rapports et statistiques : 8 modèles, filtres (période, cycle, liste, matière, enseignant, salle, étudiant), exports.

Le taux de présence suit la règle commune : présents / (présents + absents). Le modèle de la base n'a pas de
statut « retard » dans `presence` : les retards ne sont donc pas comptés ici (les pointages du serveur local les portent).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

from app_responsable.services.consultation_service import duree_heures
from commun.metier import ErreurMetier
from commun.repositories.consultation_repository import ConsultationRepository
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.repositories.rapport_repository import RapportRepository
from commun.repositories.suivi_repository import SuiviRepository
from commun.utils.export import vers_excel, vers_pdf
from commun.utils.taux import taux_presence

TYPES_RAPPORT = {
    "general": "Rapport général du département",
    "groupe": "Rapport de présence par groupe",
    "matiere": "Rapport de présence par matière",
    "etudiant": "Rapport individuel par étudiant",
    "enseignant": "Rapport par enseignant",
    "salle": "Rapport d'occupation des salles",
    "particulieres": "Rapport des séances particulières",
    "pv": "Rapport des absences collectives (PV)",
}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LIBELLES_TYPE = {"enseignant_absent": "Enseignant absent", "pv_absence_collective": "PV d'absence collective"}


@dataclass(frozen=True)
class FiltresRapport:
    type: str = "general"
    du: str = ""
    au: str = ""
    niveau_id: int | None = None
    groupe_id: int | None = None
    matiere_id: int | None = None
    enseignant_id: int | None = None
    salle_id: int | None = None
    etudiant_id: int | None = None


@dataclass(frozen=True)
class ResultatRapport:
    titre: str
    periode: str
    synthese: dict
    colonnes: tuple[str, ...]
    lignes: tuple[tuple, ...]
    tendance: tuple[tuple[str, int, int], ...]      # (date, présents, absents) sur les 7 derniers jours de la période

    def excel(self) -> bytes:
        return vers_excel(self.titre, list(self.colonnes), [list(l) for l in self.lignes])

    def pdf(self) -> bytes:
        return vers_pdf(self.titre, list(self.colonnes), [list(l) for l in self.lignes])


def _controler_periode(du: str, au: str) -> None:
    for valeur in (du, au):
        try:
            if valeur:
                if not DATE.match(valeur):
                    raise ValueError(valeur)
                date.fromisoformat(valeur)
        except ValueError:
            raise ErreurMetier("Date invalide : utilisez le format AAAA-MM-JJ.") from None
    if du and au and du > au:
        raise ErreurMetier("La date de début doit précéder la date de fin.")


def _taux(presents: int, absents: int) -> int | str:
    """Taux pour les tableaux : « — » quand il n'y a pas de présence (jamais 0 % par défaut)."""
    taux = taux_presence(presents, absents)
    return "—" if taux is None else taux


def _agreger(presences: list[dict], cle) -> dict:
    """{clé: (présents, absents)} à partir des présences."""
    resultat: dict = {}
    for p in presences:
        pr, ab = resultat.get(cle(p), (0, 0))
        resultat[cle(p)] = (pr + (p["statut"] == "present"), ab + (p["statut"] == "absent"))
    return resultat


class RapportService:
    def __init__(self, rapports: RapportRepository | None = None, pedagogie: PedagogieRepository | None = None,
                 consultation: ConsultationRepository | None = None, suivi: SuiviRepository | None = None):
        self._rapports = rapports or RapportRepository()
        self._pedagogie = pedagogie or PedagogieRepository()
        self._consultation = consultation or ConsultationRepository()
        self._suivi = suivi or SuiviRepository()

    def generer(self, f: FiltresRapport) -> ResultatRapport:
        if f.type not in TYPES_RAPPORT:
            raise ErreurMetier("Type de rapport inconnu.")
        _controler_periode(f.du, f.au)

        base = [dict(r) for r in self._rapports.presences() if self._retient(dict(r), f)]
        presences = [p for p in base if (not f.du or p["date_saisie"][:10] >= f.du) and (not f.au or p["date_saisie"][:10] <= f.au)]
        seances = [dict(s) for s in self._pedagogie.lister_seances(
            groupe_id=f.groupe_id, matiere_id=f.matiere_id, enseignant_id=f.enseignant_id,
            salle_id=f.salle_id, niveau_id=f.niveau_id)]
        notifications = [dict(n) for n in self._suivi.notifications("toutes")
                         if (not f.du or n["date_seance"] >= f.du) and (not f.au or n["date_seance"] <= f.au)]

        presents = sum(1 for p in presences if p["statut"] == "present")
        absents = sum(1 for p in presences if p["statut"] == "absent")
        synthese = {
            "seances": len(seances), "etudiants": len({p["etudiant_id"] for p in presences}),
            "presents": presents, "absents": absents, "taux_presence": taux_presence(presents, absents),
        }
        colonnes, lignes = self._lignes(f, presences, seances, notifications)
        return ResultatRapport(
            titre=TYPES_RAPPORT[f.type],
            periode=f"Du {f.du or 'début'} au {f.au or 'aujourd’hui'}" if (f.du or f.au) else "Toutes les périodes",
            synthese=synthese, colonnes=colonnes, lignes=lignes,
            tendance=self._tendance(base, f.au))

    @staticmethod
    def _retient(p: dict, f: FiltresRapport) -> bool:
        return ((f.niveau_id is None or p["niveau_id"] == f.niveau_id)
                and (f.groupe_id is None or p["liste_id"] == f.groupe_id)
                and (f.matiere_id is None or p["matiere_id"] == f.matiere_id)
                and (f.enseignant_id is None or p["enseignant_id"] == f.enseignant_id)
                and (f.salle_id is None or p["salle_id"] == f.salle_id)
                and (f.etudiant_id is None or p["etudiant_id"] == f.etudiant_id))

    @staticmethod
    def _tendance(base: list[dict], au: str) -> tuple[tuple[str, int, int], ...]:
        fin = date.fromisoformat(au) if au else date.today()
        jours = [(fin - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
        compte = {j: [0, 0] for j in jours}
        for p in base:
            jour = p["date_saisie"][:10]
            if jour in compte:
                compte[jour][0 if p["statut"] == "present" else 1] += 1
        return tuple((j, compte[j][0], compte[j][1]) for j in jours)

    def _lignes(self, f: FiltresRapport, presences: list[dict], seances: list[dict], notifications: list[dict]):
        if f.type == "general":
            par_rapport: dict = {}
            for p in presences:
                entree = par_rapport.setdefault(p["rapport_id"], {"date": p["date_saisie"][:10], "matiere": p["matiere"],
                                                                 "groupe": p["groupe"], "pr": 0, "ab": 0})
                entree["pr"] += p["statut"] == "present"
                entree["ab"] += p["statut"] == "absent"
            lignes = [(e["date"], e["matiere"], e["groupe"], e["pr"], e["ab"], _taux(e["pr"], e["ab"]))
                      for e in sorted(par_rapport.values(), key=lambda e: e["date"])]
            return ("Date", "Matière", "Groupe", "Présents", "Absents", "Taux (%)"), tuple(lignes)

        if f.type == "groupe":
            agg = _agreger(presences, lambda p: p["liste_id"])
            lignes = []
            for g in self._pedagogie.lister_groupes(niveau_id=f.niveau_id):
                if f.groupe_id is not None and g["id"] != f.groupe_id:
                    continue
                pr, ab = agg.get(g["id"], (0, 0))
                lignes.append((g["nom"], f"{g['niveau']} / {g['specialite']}", g["effectif"], pr, ab, _taux(pr, ab)))
            return ("Groupe", "Niveau / Spécialité", "Effectif", "Présents", "Absents", "Taux (%)"), tuple(lignes)

        if f.type == "matiere":
            agg = _agreger(presences, lambda p: p["matiere_id"])
            seances_par = {}
            for s in seances:
                seances_par[s["matiere_id"]] = seances_par.get(s["matiere_id"], 0) + 1
            lignes = []
            for m in self._pedagogie.lister_matieres():
                if f.matiere_id is not None and m["id"] != f.matiere_id:
                    continue
                pr, ab = agg.get(m["id"], (0, 0))
                lignes.append((m["nom"], seances_par.get(m["id"], 0), pr, ab, _taux(pr, ab)))
            return ("Matière", "Séances", "Présents", "Absents", "Taux (%)"), tuple(lignes)

        if f.type == "etudiant":
            agg = _agreger(presences, lambda p: p["etudiant_id"])
            lignes = []
            for e in self._consultation.etudiants(""):
                if f.etudiant_id is not None and e["id"] != f.etudiant_id:
                    continue
                if f.niveau_id is not None and e["niveau_id"] != f.niveau_id:
                    continue
                pr, ab = agg.get(e["id"], (0, 0))
                lignes.append((e["matricule"], f"{e['prenom']} {e['nom']}", f"{e['niveau']} / {e['specialite']}",
                               pr, ab, _taux(pr, ab)))
            return ("Matricule", "Étudiant", "Niveau / Spéc.", "Présents", "Absents", "Taux (%)"), tuple(lignes)

        if f.type == "enseignant":
            heures: dict[int, float] = {}
            for s in seances:
                heures[s["enseignant_id"]] = heures.get(s["enseignant_id"], 0) + duree_heures(s["heure_debut"], s["heure_fin"])
            nb_seances: dict[int, int] = {}
            for s in seances:
                nb_seances[s["enseignant_id"]] = nb_seances.get(s["enseignant_id"], 0) + 1
            lignes = []
            for e in self._consultation.enseignants(""):
                if f.enseignant_id is not None and e["id"] != f.enseignant_id:
                    continue
                lignes.append((f"{e['prenom']} {e['nom']}", e["email"], nb_seances.get(e["id"], 0),
                               round(heures.get(e["id"], 0), 1), e["absences"]))
            return ("Enseignant", "E-mail", "Séances", "Heures", "Absences signalées"), tuple(lignes)

        if f.type == "salle":
            heures: dict[int, float] = {}
            nb_seances: dict[int, int] = {}
            for s in seances:
                heures[s["salle_id"]] = heures.get(s["salle_id"], 0) + duree_heures(s["heure_debut"], s["heure_fin"])
                nb_seances[s["salle_id"]] = nb_seances.get(s["salle_id"], 0) + 1
            lignes = []
            for s in self._consultation.salles(""):
                if f.salle_id is not None and s["id"] != f.salle_id:
                    continue
                h = heures.get(s["id"], 0)
                lignes.append((s["nom"], s["type"] or "Non renseigné", nb_seances.get(s["id"], 0), round(h, 1),
                               min(100, int(h * 100 / 36 + 0.5))))
            return ("Salle", "Type", "Séances", "Heures", "Occupation (%)"), tuple(lignes)

        if f.type == "particulieres":
            lignes = tuple((n["date_seance"], LIBELLES_TYPE.get(n["type"], n["type"]),
                            n["matiere"] or "—", n["salle"] or "—", n["enseignant"] or "—",
                            "Traitée" if n["lue"] else "Non traitée") for n in notifications)
            return ("Date", "Type", "Séance", "Salle", "Enseignant", "Statut"), lignes

        pv = [dict(r) for r in self._suivi.pv(f.du, f.au, "")]
        lignes = tuple((f"PV-{p['date_seance'][:4]}-{p['id']:03d}", p["date_seance"], p["seance"], p["groupe"], p["salle"],
                        p["enseignant"], p["effectif"]) for p in pv)
        return ("N° PV", "Date", "Séance", "Groupe", "Salle", "Enseignant", "Effectif"), lignes

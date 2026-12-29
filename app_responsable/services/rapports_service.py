"""Feuilles de présence (EF-28) et taux de présence et d'occupation (EF-29)."""
from __future__ import annotations

from datetime import date, timedelta

from app_admin.services.communs import ErreurMetier as ErreurFormat, date_fr, lire_periode
from app_responsable.services.consultation_service import duree_heures
from app_responsable.services.tableau_de_bord_service import JOURS_DE_COURS, jour_de, maintenant
from commun.metier import ErreurMetier
from commun.repositories.rapport_repository import RapportRepository
from commun.utils.texte import cle_comparaison, entier

STATUTS = {"PRESENT": "Présent", "EN_RETARD": "En retard", "ABSENT": "Absent", "SORTIE_NON_BADGEE": "Sortie non badgée"}


def debut_semaine(jour: date) -> date:
    return jour - timedelta(days=(jour.weekday() + 1) % 7)


def _periode(filtres: dict) -> tuple[str, str]:
    try:
        return lire_periode(filtres.get("du", ""), filtres.get("au", ""))
    except ErreurFormat as e:
        raise ErreurMetier(str(e)) from None


class RapportsService:
    def __init__(self, repo: RapportRepository | None = None):
        self._repo = repo or RapportRepository()

    def feuilles(self, filtres: dict) -> list[dict]:
        du, au = _periode(filtres)
        texte = cle_comparaison(filtres.get("texte", ""))
        lignes = self._repo.presences(entier(filtres.get("matiere")), entier(filtres.get("groupe")),
                                      entier(filtres.get("salle")), du, au)
        voulu = {c: entier(filtres.get(c)) for c in ("niveau", "enseignant", "etudiant")}
        lignes = [r for r in lignes
                  if (voulu["etudiant"] is None or r["etudiant_id"] == voulu["etudiant"])
                  and (voulu["enseignant"] is None or r["enseignant_id"] == voulu["enseignant"])
                  and (voulu["niveau"] is None or str(voulu["niveau"]) in (r["niveaux"] or "").split(","))]
        return [dict(r) | {"date_fr": date_fr(r["date"]), "statut_libelle": STATUTS[r["statut"]],
                           "groupe": r["groupe"] or "—"}
                for r in lignes if texte in cle_comparaison(f"{r['matricule']} {r['etudiant']}")]

    def taux(self, par: str, filtres: dict) -> list[dict]:
        """par : « etudiant », « matiere » ou « groupe »."""
        totaux: dict[str, list[int]] = {}
        for r in self.feuilles(filtres):
            nom = f"{r['matricule']} — {r['etudiant']}" if par == "etudiant" else r[par]
            compte = totaux.setdefault(nom, [0, 0, 0])
            compte[0] += r["statut"] != "ABSENT"
            compte[1] += 1
            compte[2] += r["statut"] == "EN_RETARD"
        return [{"nom": nom, "presences": p, "retards": n, "absences": t - p, "taux": f"{round(100 * p / t)} %"}
                for nom, (p, t, n) in sorted(totaux.items())]

    def synthese(self, filtres: dict) -> dict:
        """Indicateurs en tête d'écran et présences des 7 derniers jours de la période."""
        lignes = self.feuilles(filtres)
        _, au = _periode(filtres)
        fin = date.fromisoformat(au) if au else maintenant().date()
        jours = [(fin - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
        absents = sum(r["statut"] == "ABSENT" for r in lignes)
        presents = len(lignes) - absents
        return {"seances": len({r["seance_id"] for r in lignes}), "etudiants": len({r["etudiant_id"] for r in lignes}),
                "presents": presents, "retards": sum(r["statut"] == "EN_RETARD" for r in lignes), "absents": absents,
                "taux": f"{round(100 * presents / len(lignes))} %" if lignes else "—",
                "jours": [(date_fr(j)[:5], sum(r["date"] == j and r["statut"] != "ABSENT" for r in lignes),
                           sum(r["date"] == j and r["statut"] == "EN_RETARD" for r in lignes),
                           sum(r["date"] == j and r["statut"] == "ABSENT" for r in lignes)) for j in jours]}

    def occupation(self, filtres: dict) -> list[dict]:
        du, au = _periode(filtres)
        dimanche = debut_semaine(maintenant().date())
        debut = date.fromisoformat(du) if du else dimanche
        fin = date.fromisoformat(au) if au else debut + timedelta(days=6)
        if fin < debut or (fin - debut).days > 366:
            raise ErreurMetier("Choisissez une période d'un an au plus, dont le début précède la fin.")
        try:
            par_jour = float((filtres.get("ouverture") or "6").replace(",", "."))
        except ValueError:
            raise ErreurMetier("Heures d'ouverture par jour : saisissez un nombre, par exemple 6.") from None
        if not 0 < par_jour <= 24:
            raise ErreurMetier("Les heures d'ouverture par jour doivent être comprises entre 0 et 24.")
        jours = sum(jour_de(debut + timedelta(days=i)) in JOURS_DE_COURS for i in range((fin - debut).days + 1))
        ouverture = jours * par_jour
        heures: dict[int, float] = {}
        for s in self._repo.horaires(debut.isoformat(), fin.isoformat()):
            heures[s["idsalle"]] = heures.get(s["idsalle"], 0) + duree_heures(s["debut"], s["fin"])
        periode = f"{date_fr(debut.isoformat())} – {date_fr(fin.isoformat())}"
        return [{"nom": r["nom"], "periode": periode, "heures": round(heures.get(r["id"], 0), 1),
                 "ouverture": ouverture,
                 "taux": f"{round(100 * heures.get(r['id'], 0) / ouverture)} %" if ouverture else "—"}
                for r in self._repo.salles()]

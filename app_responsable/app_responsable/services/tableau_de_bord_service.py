"""Calculs du tableau de bord Responsable (règles reprises de DashboardService.java).

Règles conservées :
 - cours en cours : séance du jour actuel avec heure_debut <= heure actuelle < heure_fin ;
 - salle libre : salle sans cours en cours à cet instant ;
 - taux de présence : présents / (présents + absents), arrondi, calculé sur toutes les présences ;
 - activité récente : les 10 dernières présences saisies.
Corrections : le taux se calcule sur les tables rapport/presence (le modèle Java ne correspondait plus à ce qu'écrit
l'application Enseignant) ; la classe d'une séance se déduit de sa liste.
"""
from __future__ import annotations

from datetime import datetime

from commun.models.tableau_de_bord import (
    Activite, CoursEnCours, DonneesTableauDeBord, EtatSalles, Repartition, Statistiques,
)
from commun.repositories.tableau_de_bord_repository import TableauDeBordRepository

JOURS_PAR_RANG = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")   # datetime.weekday()
JOURS_DE_COURS = ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi")                # jours proposés pour une séance
LIMITE_ACTIVITE = 10


def maintenant() -> datetime:
    """Horloge unique du tableau de bord (remplaçable dans les tests)."""
    return datetime.now()


def jour_de(instant: datetime) -> str:
    return JOURS_PAR_RANG[instant.weekday()]


class TableauDeBordService:
    def __init__(self, repository: TableauDeBordRepository | None = None):
        self._repo = repository or TableauDeBordRepository()

    def charger(self) -> DonneesTableauDeBord:
        instant = maintenant()
        jour, heure = jour_de(instant), instant.strftime("%H:%M")
        presents, absents = self._repo.compter_presences()
        stats = Statistiques(
            etudiants=self._repo.compter("etudiant"), enseignants=self._repo.compter("enseignant"),
            listes=self._repo.compter("liste"), seances=self._repo.compter("seance"), presents=presents, absents=absents)

        cours = tuple(CoursEnCours(
            matiere=r["matiere"], type=r["type"] or "Cours", salle=r["salle"], debut=r["heure_debut"], fin=r["heure_fin"],
            enseignant=f"{r['prenom_ens']} {r['nom_ens']}".strip(), classe=f"{r['niveau']} {r['specialite']}".strip(),
        ) for r in self._repo.cours_en_cours(jour, heure))

        toutes, occupees = self._repo.toutes_les_salles(), self._repo.salles_occupees(jour, heure)
        salles = EtatSalles(libres=tuple(s for s in toutes if s not in occupees), total=len(toutes))

        activites = tuple(Activite(
            etudiant=f"{r['prenom']} {r['nom']}".strip() or "Inconnu", present=r["statut"] == "present",
            matiere=r["matiere"], date=str(r["date_saisie"])[:10],
        ) for r in self._repo.activite_recente(LIMITE_ACTIVITE))

        par_classe = tuple(Repartition(f"{n} {s}".strip(), c) for n, s, c in self._repo.etudiants_par_classe())
        par_jour_brut = self._repo.seances_par_jour()
        par_jour = tuple(Repartition(j, par_jour_brut.get(j, 0)) for j in JOURS_DE_COURS)
        return DonneesTableauDeBord(instant, jour, heure, stats, cours, salles, activites, par_classe, par_jour)

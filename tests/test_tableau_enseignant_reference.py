"""Tableau de bord enseignant et profil sur une base temporaire de référence."""
from tests.test_fiche_presence_reference import service as base_reference  # fixture
from app_enseignant.services.tableau_de_bord_service import TableauDeBordService
from app_enseignant.services.profil_service import ProfilService


def test_statistiques(base_reference):
    donnees = TableauDeBordService().charger(1)
    stats = donnees.statistiques
    assert (stats.etudiants, stats.seances_realisees) == (3, 1)
    assert (stats.presents, stats.absents, stats.taux_presence) == (2, 1, 67)
    assert donnees.presence_par_matiere[0].valeur == 67


def test_absences(base_reference):
    donnees = TableauDeBordService().charger(1)
    assert len(donnees.etudiants_plus_absents) == 1
    assert donnees.etudiants_plus_absents[0].matricule == "TEST003"


def test_profil(base_reference):
    profil = ProfilService().obtenir_profil(1)
    assert profil["nom"] == "Martin"
    assert profil["seances_absent"] == 0

"""Responsable : vue hebdomadaire par enseignant / groupe / salle, et mise en évidence des conflits."""
import flet as ft
import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.seances_service import SeancesService
from app_responsable.services.vue_semaine import semaine
from app_responsable.views.pedagogie_views import EcranEmploisDuTemps
from commun.repositories.pedagogie_repository import PedagogieRepository
from tests.outils_responsable import ACTEUR, base  # noqa: F401  (fixture)
from tests.outils_ui import FaussePage


def seance(**surcharges):
    valeurs = {"jour": "Mardi", "heure_debut": "10:00", "heure_fin": "11:30", "enseignant_id": "1", "matiere_id": "1",
               "salle_id": "1", "type_id": "3", "liste_id": "1"}
    return {**valeurs, **surcharges}


def test_semaine_groupe_par_jour_et_triee_par_heure(base):
    s = SeancesService()
    s.creer(ACTEUR, seance(jour="Lundi", heure_debut="14:00", heure_fin="15:00", salle_id="2", enseignant_id="1", liste_id="1"))
    s.creer(ACTEUR, seance(jour="Lundi", heure_debut="10:00", heure_fin="11:00", salle_id="2", enseignant_id="1", liste_id="1"))
    lignes = [dict(r) for r in PedagogieRepository().lister_seances()]
    par_jour = semaine(lignes, "enseignant", 1)
    assert list(par_jour) == ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi"]
    assert [x["heure_debut"] for x in par_jour["Lundi"]] == ["08:00", "10:00", "14:00"]
    assert len(par_jour["Mardi"]) == 0


def test_semaine_filtre_selon_la_vue(base):
    lignes = [dict(r) for r in PedagogieRepository().lister_seances()]
    assert len(semaine(lignes, "groupe", 1)["Lundi"]) == 1
    assert semaine(lignes, "salle", 2)["Lundi"] == []
    with pytest.raises(ValueError):
        semaine(lignes, "inconnue", 1)


def test_conflits_deja_presents_sont_signales_dans_les_deux_sens(base):
    """Un conflit déjà en base (ex. ancien import) n'est pas bloqué par le service : il doit être signalé."""
    s = SeancesService()
    assert s.seances_en_conflit() == set()
    # insertion directe par le dépôt, pour simuler une donnée antérieure aux contrôles
    PedagogieRepository().creer_seance(ACTEUR, {"jour": "Lundi", "heure_debut": "09:00", "heure_fin": "10:00", "enseignant_id": 2,
                                                "matiere_id": 1, "salle_id": 2, "type_id": 3, "liste_id": 1}, "conflit de test")
    # la séance 1 (Lundi 08:00-09:30, groupe 1) et la nouvelle (Lundi 09:00-10:00, même groupe) se chevauchent
    assert len(s.seances_en_conflit()) == 2


def test_ecran_semaine_par_salle_et_retour_a_la_liste(base):
    page, ctx = FaussePage(), ContexteResponsable(ACTEUR)
    ecran = EcranEmploisDuTemps(page, ctx, SeancesService(), PedagogieRepository())
    ecran._affichage.value = "salle"
    ecran._changer_affichage()
    assert ecran._cible.visible and ecran._cible.value == "1"
    assert isinstance(ecran._zone.content, ft.Control)
    ecran._affichage.value = "liste"
    ecran._changer_affichage()
    assert ecran._cible.visible is False

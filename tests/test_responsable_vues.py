"""Responsable : chaque section du menu produit son écran ; les actions d'écran se comportent comme prévu."""
import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import SECTIONS, sections_pour
from app_responsable.services.groupes_service import GroupesService
from app_responsable.views.pedagogie_views import EcranGroupes
from app_responsable.views.rapports_view import EcranRapports
from app_responsable.views.suivi_views import EcranNotifications
from app_responsable.services.suivi_service import SuiviService
from app_responsable.services.rapport_service import RapportService
from commun.repositories.consultation_repository import ConsultationRepository
from commun.repositories.pedagogie_repository import PedagogieRepository
from tests.outils_responsable import ACTEUR, base, inserer  # noqa: F401  (fixture)
from tests.outils_ui import FaussePage


def test_treize_sections_et_chacune_a_un_ecran(base):
    assert len(SECTIONS) == 13
    page = FaussePage()
    for section in sections_pour(ContexteResponsable(ACTEUR)):
        assert section.fabrique is not None, section.cle
        assert isinstance(section.fabrique(page, lambda cle: None), ft.Control), section.cle


def test_membres_d_un_groupe_ouvre_puis_revient_a_la_liste(base):
    page, ctx = FaussePage(), ContexteResponsable(ACTEUR)
    ecran = EcranGroupes(page, ctx, GroupesService(), PedagogieRepository())
    liste = ecran.construire().content
    groupe = next(g for g in GroupesService().lister({}) if g["nom"] == "M1_ISI")
    ecran._ouvrir_membres(groupe)
    assert ecran.construire().content is not liste
    ecran._revenir()
    assert ecran.construire().content is not None


def test_notifications_tout_traiter_affiche_le_resultat(base):
    inserer(base, "INSERT INTO notification(horodatage,type,seance_id,date_seance,message,lue) "
                  "VALUES ('2026-01-05 08:40:00','enseignant_absent',1,'2026-01-05','Absent',0)")
    page, ctx = FaussePage(), ContexteResponsable(ACTEUR)
    ecran = EcranNotifications(page, ctx, SuiviService())
    ecran._tout()
    assert SuiviService().nb_non_traitees() == 0


def test_rapports_generent_et_affichent_les_statistiques(base):
    page, ctx = FaussePage(), ContexteResponsable(ACTEUR)
    ecran = EcranRapports(page, ctx, RapportService(), PedagogieRepository(), ConsultationRepository())
    ecran._type.value = "matiere"
    ecran._generer()
    assert ecran._resultat is not None and ecran._resultat.titre.startswith("Rapport de présence par matière")
    assert len(ecran._zone.controls) == 1
    ecran._type.value = "inconnu"
    ecran._generer()
    assert ecran._resultat is None and ecran._zone.controls == []


def test_ecran_en_erreur_affiche_un_message_au_lieu_de_faire_tomber_l_application(base, monkeypatch):
    import sqlite3
    from app_responsable import navigation

    def en_panne(page, naviguer, ctx):
        raise sqlite3.OperationalError("no such table: parametre_seuil")

    def textes(c):
        out = [c.value] if isinstance(c, ft.Text) else []
        for attr in ("content", "controls"):
            v = getattr(c, attr, None)
            for enfant in (v if isinstance(v, list) else [v] if v is not None else []):
                out += textes(enfant)
        return out

    monkeypatch.setitem(navigation.ECRANS, "parametres", en_panne)
    section = next(s for s in sections_pour(ContexteResponsable(ACTEUR)) if s.cle == "parametres")
    ecran = section.fabrique(FaussePage(), lambda cle: None)
    assert isinstance(ecran, ft.Control)
    assert any("n'a pas pu s'afficher" in t for t in textes(ecran))

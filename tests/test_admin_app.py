"""Application Administrateur : sections, ouverture de session, expiration après 30 min d'inactivité (ES-05)."""
import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.main import DUREE_INACTIVITE_S, MSG_EXPIREE, Application
from app_admin.navigation import SECTIONS, sections_pour
from commun.models.compte import CompteAdministrateur
from commun.utils.navigation import valider_sections
from tests.outils_admin import ADMIN, chemin_de
from tests.outils_ui import FaussePage, texte_bandeau

COMPTE = CompteAdministrateur(1, "admin")


class Horloge:
    t = 1000.0

    def __call__(self):
        return self.t


def test_sections_admin():
    valider_sections(SECTIONS)
    assert [s.cle for s in SECTIONS] == ["utilisateurs", "agents", "badges", "salles", "points_controle", "niveaux",
                                         "specialites", "emplois_du_temps", "journal_acces", "historique"]
    assert len({s.icone for s in SECTIONS}) == len(SECTIONS)


def test_changer_de_section_compte_comme_activite(monkeypatch):
    from app_admin import navigation
    touches = []
    monkeypatch.setitem(navigation.ECRANS, "salles", lambda page, ctx: ft.Text(ctx.compte.username))
    sections = {s.cle: s for s in sections_pour(ContexteAdmin(COMPTE, lambda: touches.append(1)))}
    assert sections["salles"].fabrique(FaussePage(), lambda c: None).value == "admin" and touches == [1]


def test_tous_les_ecrans_s_ouvrent(jeu, monkeypatch):
    monkeypatch.setenv("PRESENCES_DB", chemin_de(jeu))
    for s in sections_pour(ContexteAdmin(ADMIN)):
        assert s.fabrique(FaussePage(), lambda c: None) is not None, s.cle


def test_session_puis_expiration(jeu, monkeypatch):
    monkeypatch.setenv("PRESENCES_DB", chemin_de(jeu))
    page, h = FaussePage(), Horloge()
    app = Application(page, horloge=h)
    app.demarrer()
    assert page.title == "Authentification - Administration"
    app.ouvrir_session(COMPTE)
    assert page.title == "Système de Présence - Administrateur" and app.coque is not None
    h.t += DUREE_INACTIVITE_S - 1
    assert not app.verifier_expiration()
    app.toucher()                                    # une action repousse l'expiration
    h.t += DUREE_INACTIVITE_S - 1
    assert not app.verifier_expiration()
    h.t += 2
    assert app.verifier_expiration()
    assert app.compte is None and app.coque is None and page.title == "Authentification - Administration"
    assert texte_bandeau(app._vue_connexion._bandeau) == MSG_EXPIREE
    assert not app.verifier_expiration()             # déjà déconnecté : rien à faire

import asyncio

import flet as ft
import pytest

from app_responsable.controllers.connexion_controller import ConnexionController, MSG_CHAMPS_VIDES, MSG_REFUSE, MSG_SUCCES
from app_responsable.main import Application, TITRE_CONNEXION, TITRE_SESSION
from app_responsable.services.authentification_service import AuthentificationService
from app_responsable.views import connexion_view
from app_responsable.views.connexion_view import ConnexionView
from commun.database.connexion import connecter
from commun.models.compte import CompteResponsable
from commun.repositories.responsable_repository import ResponsableRepository
from commun.utils.composants import afficher_bandeau, bandeau_message, champ_texte, confirmer, masquer_bandeau
from commun.utils.securite import hacher_mot_de_passe
from commun.utils.theme import appliquer_theme, creer_theme, mode_ecran
from tests.outils_ui import FaussePage, texte_bandeau


@pytest.fixture
def controller(bd, monkeypatch):
    monkeypatch.setattr(connexion_view, "DELAI_AVANT_OUVERTURE_S", 0)
    monkeypatch.setenv("PRESENCES_DB", bd.execute("PRAGMA database_list").fetchone()[2])   # le tableau de bord lit cette base de test
    bd.execute("INSERT INTO responsable(id,username,mot_de_passe,nom,prenom) VALUES (1,'admin',?,'Dupont','Marie')",
               (hacher_mot_de_passe("secret", iterations=1000),))
    bd.commit()
    chemin = bd.execute("PRAGMA database_list").fetchone()[2]
    return ConnexionController(AuthentificationService(ResponsableRepository(lambda: connecter(chemin))))


def vue(controller, largeur=1280):
    page, reussites = FaussePage(largeur), []
    v = ConnexionView(page, controller, reussites.append)
    return page, v, reussites


def soumettre(v, user, mdp):
    v.champ_utilisateur.value, v.champ_mot_de_passe.value = user, mdp
    asyncio.run(v._soumettre())


# ---------- thème et composants ---------------------------------------------------------
def test_points_de_rupture():
    assert [mode_ecran(w) for w in (320, 767, 768, 1099, 1100, 2000, None, 0)] == ["mobile", "mobile", "tablette", "tablette", "bureau", "bureau", "bureau", "bureau"]


def test_appliquer_theme():
    page = FaussePage()
    appliquer_theme(page, "Titre")
    assert page.title == "Titre" and page.padding == 0 and page.theme is not None and page.bgcolor == "#F8FAFC"
    assert creer_theme().color_scheme.primary == "#6366F1"


def test_bandeau():
    b = bandeau_message()
    assert not b.visible
    afficher_bandeau(b, "Erreur", succes=False)
    assert b.visible and texte_bandeau(b) == "Erreur"
    afficher_bandeau(b, "OK", succes=True)
    assert texte_bandeau(b) == "OK"
    masquer_bandeau(b)
    assert not b.visible and texte_bandeau(b) is None


def test_champ_texte_expose_le_textfield():
    c = champ_texte("Mot de passe", mot_de_passe=True)
    assert isinstance(c.data, ft.TextField) and c.data.password and c.data.can_reveal_password


def test_dialogue_de_confirmation():
    page, appels = FaussePage(), []
    confirmer(page, "Titre", "Message", lambda: appels.append("ok"))
    d = page.dialogue
    assert isinstance(d, ft.AlertDialog) and d.modal and d.title.value == "Titre" and d.content.value == "Message"
    d.actions[0].on_click(None)                       # Annuler
    assert page.dialogue is None and appels == []
    confirmer(page, "T", "M", lambda: appels.append("ok"))
    page.dialogue.actions[1].on_click(None)           # OK
    assert page.dialogue is None and appels == ["ok"]


# ---------- écran de connexion ---------------------------------------------------------------
@pytest.mark.parametrize("largeur", [320, 700, 900, 1280, 1920, None])
def test_construction_responsive(controller, largeur):
    _, v, _ = vue(controller, largeur)
    racine = v.construire()
    assert racine is not None
    if mode_ecran(largeur) == "mobile":
        assert isinstance(racine, ft.Container)
    else:
        assert isinstance(racine, ft.Row) and len(racine.controls) == 2     # panneau de marque + formulaire


def test_reconstruction_apres_redimensionnement_conserve_la_saisie(controller):
    page, v, _ = vue(controller, 1280)
    page.add(v.construire())
    v.champ_utilisateur.value = "marie"
    page.width = 500
    v.redimensionner()
    assert v.champ_utilisateur.value == "marie" and len(page.controls) == 1


def test_champs_vides(controller):
    page, v, ok = vue(controller)
    soumettre(v, "", "")
    assert texte_bandeau(v._bandeau) == MSG_CHAMPS_VIDES and ok == []
    assert not v._bouton.disabled and not v._occupe


def test_mauvais_mot_de_passe_efface_le_mot_de_passe_seulement(controller):
    _, v, ok = vue(controller)
    soumettre(v, "admin", "faux")
    assert texte_bandeau(v._bandeau) == MSG_REFUSE and v.champ_mot_de_passe.value == "" and v.champ_utilisateur.value == "admin" and ok == []
    assert v._zone_mdp.offset.x == 0           # le « tremblement » se termine à sa position d'origine


def test_connexion_reussie(controller):
    _, v, ok = vue(controller)
    soumettre(v, " admin ", " secret ")
    assert len(ok) == 1 and isinstance(ok[0], CompteResponsable) and ok[0].username == "admin"
    assert texte_bandeau(v._bandeau) == MSG_SUCCES
    assert not v._bouton.disabled


def test_pas_de_double_soumission(controller):
    _, v, ok = vue(controller)
    v.champ_utilisateur.value, v.champ_mot_de_passe.value = "admin", "secret"

    async def deux():
        await asyncio.gather(v._soumettre(), v._soumettre())
    asyncio.run(deux())
    assert len(ok) == 1


def test_le_message_precedent_est_efface_a_chaque_essai(controller):
    _, v, _ = vue(controller)
    soumettre(v, "", "")
    soumettre(v, "admin", "faux")
    assert texte_bandeau(v._bandeau) == MSG_REFUSE


def test_entree_sur_mot_de_passe_valide(controller):
    _, v, _ = vue(controller)
    assert v.champ_mot_de_passe.on_submit is not None and v.champ_utilisateur.autofocus


# ---------- application : navigation et déconnexion -----------------------------------------------------
def test_cycle_connexion_session_deconnexion(controller):
    page = FaussePage()
    app = Application(page, controller)
    app.demarrer()
    assert page.title == TITRE_CONNEXION and len(page.controls) == 1 and app.compte is None
    vue_connexion = app._vue_connexion
    vue_connexion.champ_utilisateur.value, vue_connexion.champ_mot_de_passe.value = "admin", "secret"
    asyncio.run(vue_connexion._soumettre())
    assert app.compte.username == "admin" and page.title == TITRE_SESSION and len(page.controls) == 1 and app._vue_connexion is None

    # déconnexion : confirmation ; Annuler garde la session, OK la ferme
    app.coque.demander_deconnexion()
    assert page.dialogue.title.value == "Déconnexion" and page.dialogue.content.value == "Êtes-vous sûr de vouloir vous déconnecter ?"
    page.dialogue.actions[0].on_click(None)
    assert app.compte is not None and app.coque is not None
    app.coque.demander_deconnexion()
    page.dialogue.actions[1].on_click(None)
    assert app.compte is None and app.coque is None and page.title == TITRE_CONNEXION
    assert app._vue_connexion.champ_mot_de_passe.value in ("", None)


def test_redimensionnement_sur_la_connexion_et_apres(controller):
    page = FaussePage(1280)
    app = Application(page, controller)
    app.demarrer()
    page.width = 400
    page.on_resize(None)
    assert isinstance(page.controls[0], ft.Container)          # version mobile
    app.ouvrir_session(CompteResponsable(1, "admin"))
    page.width = 1400
    page.on_resize(None)                                        # la coque s'adapte, sans erreur
    assert len(page.controls) == 1 and app.coque._mode == "bureau"

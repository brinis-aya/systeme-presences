"""Application Enseignant : après la connexion, la coque s'ouvre directement sur le tableau de bord."""
import flet as ft
import pytest

from app_enseignant.main import Application, nom_affiche
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from commun.utils.coque import CoquePrincipale
from tests.outils_ui import FaussePage

COMPTE = {"id": 1, "username": "a_1", "nom": "MEKEMECHE", "prenom": "Aya", "email": "a@x.dz"}


def parcourir(ctrl, visite=None):
    visite = [] if visite is None else visite
    visite.append(ctrl)
    for nom in ("controls", "content"):
        enfant = getattr(ctrl, nom, None)
        for e in (enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []):
            parcourir(e, visite)
    return visite


def textes(ctrl):
    return [c.value for c in parcourir(ctrl) if isinstance(c, ft.Text)]


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO personne(idpersonne,nom,prenom,email) VALUES (1,'MEKEMECHE','Aya','a@x.dz');
        INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'a_1','h','ACTIF');
        INSERT INTO enseignant VALUES (1,NULL);
    """)
    cx.commit()
    cx.close()


def application(largeur=1400):
    page = FaussePage(largeur)
    app = Application(page)
    app.demarrer()
    return page, app


def test_demarrage_affiche_la_connexion(base):
    page, app = application()
    assert app.vue_connexion is not None and app.coque is None
    assert len(page.controls) == 1
    assert page.on_resize is not None


def test_connexion_reussie_ouvre_le_tableau_de_bord(base):
    page, app = application()
    app.ouvrir_session(COMPTE)
    assert isinstance(app.coque, CoquePrincipale) and app.vue_connexion is None
    assert app.coque.section_active.cle == "tableau_de_bord"
    assert len(page.controls) == 1
    contenu = textes(page.controls[0])
    assert "Zone de contenu" not in contenu                     # plus d'écran provisoire
    assert "Tableau de bord" in contenu and "Aya MEKEMECHE" in contenu and "Enseignant" in contenu
    assert any("Mis à jour à" in t for t in contenu)            # le vrai tableau de bord est affiché


def test_deconnexion_ramene_a_la_connexion(base):
    page, app = application()
    app.ouvrir_session(COMPTE)
    app.coque.demander_deconnexion()
    assert page.dialogue is not None
    app.afficher_connexion()
    assert app.coque is None and app.vue_connexion is not None


def test_redimensionnement_dans_la_coque(base):
    page, app = application(1400)
    app.ouvrir_session(COMPTE)
    assert not app.coque.replie
    page.width = 900
    page.on_resize(None)
    assert app.coque.replie                                     # tablette : sidebar réduite
    page.width = 500
    page.on_resize(None)
    assert not app.coque.tiroir_ouvert                          # mobile : tiroir fermé par défaut


def test_nom_affiche():
    assert nom_affiche(COMPTE) == "Aya MEKEMECHE"
    assert nom_affiche({"id": 1, "username": "a_1", "nom": "", "prenom": ""}) == "a_1"
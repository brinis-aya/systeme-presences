import shutil

import pytest

from app_responsable.controllers.connexion_controller import (
    ConnexionController, MSG_CHAMPS_VIDES, MSG_ERREUR, MSG_REFUSE, MSG_SUCCES, Statut,
)
from app_responsable.services.authentification_service import AuthentificationService
from commun.database.connexion import CHEMIN_PAR_DEFAUT, connecter
from commun.database.mise_a_jour import mettre_a_jour
from commun.repositories.responsable_repository import ResponsableRepository
from tests.outils_admin import creer_compte, fabrique
from commun.utils.securite import encapsuler_sha256_herite, hacher_mot_de_passe, verifier_mot_de_passe
import hashlib


@pytest.fixture
def service(bd, tmp_path):
    creer_compte(bd, "responsable", "admin", hacher_mot_de_passe("S3cret!", iterations=1000), "Dupont", "Marie", id_=1)
    chemin = bd.execute("PRAGMA database_list").fetchone()[2]
    return AuthentificationService(ResponsableRepository(lambda: connecter(chemin))), chemin


# ---------- service -------------------------------------------------------------
def test_identifiants_corrects(service):
    s, _ = service
    compte = s.authentifier("admin", "S3cret!")
    assert compte and compte.id == 1 and compte.libelle == "Marie Dupont"


@pytest.mark.parametrize("user,mdp", [("admin", "faux"), ("Admin", "S3cret!"), ("admin ", "S3cret!"), ("inconnu", "S3cret!"), ("admin", "s3cret!"), ("admin", "")])
def test_identifiants_incorrects(service, user, mdp):
    assert service[0].authentifier(user, mdp) is None


def test_injection_sql_sans_effet(service):
    s, _ = service
    assert s.authentifier("admin' OR '1'='1", "x") is None
    assert s.authentifier("admin' --", "x") is None


def test_compte_sans_nom_affiche_identifiant(bd):
    ResponsableRepository(fabrique(bd)).creer_si_aucun("bob", hacher_mot_de_passe("x", iterations=1000))
    chemin = bd.execute("PRAGMA database_list").fetchone()[2]
    assert AuthentificationService(ResponsableRepository(lambda: connecter(chemin))).authentifier("bob", "x").libelle == "bob"


def test_hachage_herite_remplace_apres_connexion_reussie(bd):
    sha = hashlib.sha256(b"ancien").hexdigest()
    creer_compte(bd, "responsable", "vieux", encapsuler_sha256_herite(sha), id_=3)
    chemin = bd.execute("PRAGMA database_list").fetchone()[2]
    s = AuthentificationService(ResponsableRepository(lambda: connecter(chemin)))
    assert s.authentifier("vieux", "mauvais") is None
    assert bd.execute("SELECT motdepassehash FROM utilisateur WHERE idpersonne=3").fetchone()[0].startswith("legacy_sha256$")  # inchangé si échec
    assert s.authentifier("vieux", "ancien") is not None
    nouveau = bd.execute("SELECT motdepassehash FROM utilisateur WHERE idpersonne=3").fetchone()[0]
    assert nouveau.startswith("pbkdf2_sha256$") and verifier_mot_de_passe("ancien", nouveau)
    assert s.authentifier("vieux", "ancien") is not None      # fonctionne encore après conversion


# ---------- contrôleur --------------------------------------------------------------
def test_controleur_messages_identiques_a_java(service):
    c = ConnexionController(service[0])
    assert (c.valider("", "x").statut, c.valider("x", "").message, c.valider(None, None).message) == (Statut.CHAMPS_VIDES, MSG_CHAMPS_VIDES, MSG_CHAMPS_VIDES)
    assert c.valider("   ", "   ").statut is Statut.CHAMPS_VIDES
    r = c.valider("admin", "faux")
    assert (r.statut, r.message, r.compte) == (Statut.REFUSE, MSG_REFUSE, None)
    r = c.valider("admin", "S3cret!")
    assert r.reussi and r.message == MSG_SUCCES and r.compte.username == "admin"
    assert MSG_REFUSE == "Nom d'utilisateur ou mot de passe incorrect" and MSG_SUCCES == "Connexion réussie!"


def test_controleur_trim_comme_en_java(service):
    assert ConnexionController(service[0]).valider("  admin  ", "  S3cret!  ").reussi


def test_controleur_erreur_base(tmp_path):
    service = AuthentificationService(ResponsableRepository(lambda: connecter(tmp_path / "absente.db")))
    r = ConnexionController(service).valider("admin", "x")
    assert (r.statut, r.message) == (Statut.ERREUR, MSG_ERREUR)


def test_message_refus_identique_pour_compte_inconnu_et_mauvais_mot_de_passe(service):
    c = ConnexionController(service[0])
    assert c.valider("inconnu", "x").message == c.valider("admin", "x").message


# ---------- base réellement migrée (copie, l'original n'est jamais modifié) ----------------
@pytest.mark.skipif(not CHEMIN_PAR_DEFAUT.exists(), reason="data/presences.db absente")
def test_connexion_sur_la_base_migree(tmp_path):
    copie = tmp_path / "copie.db"
    shutil.copy(CHEMIN_PAR_DEFAUT, copie)
    mettre_a_jour(copie)
    ResponsableRepository(lambda: connecter(copie)).creer_si_aucun("responsable", hacher_mot_de_passe("admin"))
    login = connecter(copie).execute("SELECT login FROM utilisateur JOIN responsabledepartement USING(idpersonne)").fetchone()[0]
    c = ConnexionController(AuthentificationService(ResponsableRepository(lambda: connecter(copie))))
    assert c.valider(login, "admin").reussi
    assert c.valider(login, "mauvais").statut is Statut.REFUSE
    assert c.valider(login.upper(), "admin").statut is Statut.REFUSE

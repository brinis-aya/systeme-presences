"""UC01 pour l'administrateur : identifiants, blocage ES-04 (5 échecs -> 15 min), traçabilité."""
from datetime import datetime, timedelta

import pytest

from app_admin.controllers.connexion_controller import ConnexionAdminController
from app_admin.services.authentification_service import AuthentificationAdminService, CompteBloque
from app_responsable.controllers.connexion_controller import MSG_REFUSE, MSG_SUCCES, Statut
from commun.repositories.administrateur_repository import AdministrateurRepository
from commun.utils.securite import verifier_mot_de_passe
from tests.outils_admin import actions, creer_admin, fabrique


class Horloge:
    def __init__(self):
        self.t = datetime(2026, 1, 5, 8, 0, 0)

    def __call__(self):
        return self.t

    def avancer(self, **kw):
        self.t += timedelta(**kw)


@pytest.fixture
def auth(bd):
    creer_admin(bd)
    h = Horloge()
    return AuthentificationAdminService(AdministrateurRepository(fabrique(bd)), horloge=h), h, bd


def test_connexion_reussie_et_tracee(auth):
    s, _, bd = auth
    compte = s.authentifier("admin", "S3cret!admin")
    assert compte.username == "admin" and type(compte).__name__ == "CompteAdministrateur"
    assert actions(bd) == [("connexion : session", "")]


def test_compte_inconnu_ou_mauvais_mot_de_passe(auth):
    s, _, _ = auth
    assert s.authentifier("inconnu", "S3cret!admin") is None
    assert s.authentifier("admin", "faux") is None
    assert s.authentifier("Admin", "S3cret!admin") is None


def test_cinq_echecs_bloquent_quinze_minutes(auth):
    s, h, bd = auth
    for _ in range(4):
        assert s.authentifier("admin", "faux") is None
    with pytest.raises(CompteBloque) as e:
        s.authentifier("admin", "faux")
    assert e.value.minutes_restantes == 15
    with pytest.raises(CompteBloque):                  # même le bon mot de passe est refusé pendant le blocage
        s.authentifier("admin", "S3cret!admin")
    h.avancer(minutes=14, seconds=30)
    with pytest.raises(CompteBloque) as e:
        s.authentifier("admin", "S3cret!admin")
    assert e.value.minutes_restantes == 1
    h.avancer(seconds=31)
    assert s.authentifier("admin", "S3cret!admin") is not None
    assert [a[0] for a in actions(bd)] == ["blocage : compte", "connexion : session"]


def test_succes_remet_le_compteur_a_zero(auth):
    s, _, bd = auth
    for _ in range(4):
        s.authentifier("admin", "faux")
    assert s.authentifier("admin", "S3cret!admin")
    for _ in range(4):
        assert s.authentifier("admin", "faux") is None     # 4 nouveaux échecs : pas encore bloqué
    assert tuple(bd.execute("SELECT tentativesechouees, dateblocage FROM utilisateur").fetchone()) == (4, None)


def test_apres_blocage_cinq_nouveaux_echecs_necessaires(auth):
    s, h, _ = auth
    for _ in range(4):
        s.authentifier("admin", "faux")
    with pytest.raises(CompteBloque):
        s.authentifier("admin", "faux")
    h.avancer(minutes=16)
    assert s.authentifier("admin", "faux") is None


def test_creer_compte_hache_le_mot_de_passe(bd):
    s = AuthentificationAdminService(AdministrateurRepository(fabrique(bd)))
    s.creer_compte("  chef  ", "motdepasse1", "Chef", "Dep", "Chef@x.dz")
    stocke = bd.execute("SELECT login, motdepassehash FROM utilisateur JOIN administrateur USING(idpersonne)").fetchone()
    assert stocke[0] == "chef" and stocke[1].startswith("pbkdf2_sha256$") and verifier_mot_de_passe("motdepasse1", stocke[1])
    with pytest.raises(ValueError):
        s.creer_compte(" ", "x", "N", "P", "e@x.dz")
    with pytest.raises(ValueError, match="déjà utilisé"):
        s.creer_compte("autre", "motdepasse1", "N", "P", "chef@x.dz")


def test_compte_supprime_refuse(auth):
    s, _, bd = auth
    bd.execute("UPDATE utilisateur SET statut = 'SUPPRIME'")
    bd.commit()
    assert s.authentifier("admin", "S3cret!admin") is None


def test_controleur(auth):
    s, _, _ = auth
    c = ConnexionAdminController(s)
    assert c.valider(" ", "x").statut is Statut.CHAMPS_VIDES
    assert c.valider("admin", "faux").message == MSG_REFUSE
    r = c.valider("admin", "S3cret!admin")
    assert r.reussi and r.message == MSG_SUCCES
    for _ in range(5):
        r = c.valider("admin", "faux")
    assert r.statut is Statut.REFUSE and "bloqué" in r.message and "15 minutes" in r.message

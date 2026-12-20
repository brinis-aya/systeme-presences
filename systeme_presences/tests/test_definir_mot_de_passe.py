"""Définition du mot de passe Responsable : le mot de passe est toujours stocké haché."""
import pytest

from app_responsable.services.authentification_service import AuthentificationService
from commun.database.connexion import connecter
from commun.database.definir_mot_de_passe import definir
from commun.database.init_db import creer_base
from commun.repositories.responsable_repository import ResponsableRepository
from commun.utils.securite import hacher_mot_de_passe


@pytest.fixture
def chemin(tmp_path):
    p = creer_base(tmp_path / "mdp.db")
    cx = connecter(p)
    cx.execute("INSERT INTO responsable(id,username,mot_de_passe) VALUES (1,'admin',?)",
               (hacher_mot_de_passe("ancien", iterations=1000),))
    cx.commit()
    cx.close()
    return p


def auth(chemin):
    return AuthentificationService(ResponsableRepository(fabrique_connexion=lambda: connecter(chemin)))


def test_mot_de_passe_ecrit_en_clair_refuse_a_la_connexion(chemin):
    cx = connecter(chemin)
    cx.execute("UPDATE responsable SET mot_de_passe = 'motdepasse-test' WHERE id = 1")
    cx.commit()
    cx.close()
    assert auth(chemin).authentifier("admin", "motdepasse-test") is None


def test_definir_permet_la_connexion_et_stocke_un_hachage(chemin):
    assert definir("admin", "motdepasse-test", fabrique_connexion=lambda: connecter(chemin)) is True
    compte = auth(chemin).authentifier("admin", "motdepasse-test")
    assert compte is not None and compte.username == "admin"
    assert auth(chemin).authentifier("admin", "faux") is None
    cx = connecter(chemin)
    stocke = cx.execute("SELECT mot_de_passe FROM responsable WHERE username='admin'").fetchone()[0]
    cx.close()
    assert stocke.startswith("pbkdf2_sha256$") and "motdepasse-test" not in stocke


def test_espaces_retires_comme_a_la_connexion(chemin):
    definir("admin", "  motdepasse-test  ", fabrique_connexion=lambda: connecter(chemin))
    assert auth(chemin).authentifier("admin", "motdepasse-test") is not None


def test_compte_inconnu_et_mot_de_passe_vide(chemin):
    assert definir("inconnu", "motdepasse-test", fabrique_connexion=lambda: connecter(chemin)) is False
    with pytest.raises(ValueError):
        definir("admin", "   ", fabrique_connexion=lambda: connecter(chemin))

"""Connexion unique : chaque rôle ouvre son espace, la déconnexion revient à la page commune."""
from unittest.mock import MagicMock

import pytest

from app_connexion.main import Portail
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.utils.securite import hacher_mot_de_passe


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    for i, (login, table) in enumerate((("adm", "administrateur"), ("resp", "responsabledepartement"),
                                        ("ens", "enseignant"), ("etu", "etudiant")), 1):
        cx.execute("INSERT INTO personne(idpersonne,nom,prenom,email) VALUES (?,?,?,?)", (i, login, "P", f"{login}@d.dz"))
        cx.execute("INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (?,?,?,'ACTIF')",
                   (i, login, hacher_mot_de_passe("secret-123")))
        if table == "etudiant":
            cx.execute("INSERT INTO etudiant VALUES (?, '0001')", (i,))
        elif table == "enseignant":
            cx.execute("INSERT INTO enseignant(idpersonne) VALUES (?)", (i,))
        else:
            cx.execute(f"INSERT INTO {table} VALUES (?)", (i,))
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))


def portail():
    page = MagicMock()
    page.width, page.height = 1280, 650
    p = Portail(page)
    p.demarrer()
    return p


@pytest.mark.parametrize("login, classe", [("adm", "app_admin"), ("resp", "app_responsable"), ("ens", "app_enseignant")])
def test_le_role_ouvre_son_espace(base, login, classe):
    p = portail()
    assert p._connecter(login, "secret-123", True) is None
    assert type(p.session).__module__ == f"{classe}.main" and p.session.coque is not None
    session = p.session
    (session.deconnecter if hasattr(session, "deconnecter") else session.afficher_connexion)()
    assert p.session is None and p.vue is not None


@pytest.mark.parametrize("login, mdp", [("resp", "faux-mot-de-passe"), ("etu", "secret-123"), ("", "")])
def test_refus(base, login, mdp):
    p = portail()
    assert p._connecter(login, mdp, False)
    assert p.session is None

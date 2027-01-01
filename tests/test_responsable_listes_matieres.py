"""Écritures du Responsable (listes et matières) sur le schéma commun."""
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from app_responsable.services.groupes_service import GroupesService
from app_responsable.services.matieres_service import MatieresService
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable

ACTEUR = CompteResponsable(id=9, username="resp", nom="R", prenom="R", email=None)

JEU = """
INSERT INTO personne(idpersonne,nom,prenom) VALUES (1,'Amrani','Sara'),(9,'Resp','R');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'sara','x','ACTIF'),(9,'resp','x','ACTIF');
INSERT INTO etudiant VALUES (1,'0001');
INSERT INTO responsabledepartement VALUES (9);
INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
"""


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))


def test_matieres(base):
    s = MatieresService()
    s.creer(ACTEUR, {"nom": "Algo"})
    with pytest.raises(ErreurMetier):
        s.creer(ACTEUR, {"nom": "algo"})
    s.modifier(ACTEUR, s.lister({})[0], {"nom": "Algorithmique"})
    ligne = s.lister({})[0]
    assert ligne["nom"] == "Algorithmique"
    s.supprimer(ACTEUR, ligne)
    assert s.lister({}) == []


def test_listes_et_membres(base):
    s = GroupesService()
    s.creer(ACTEUR, {"nom": "G1", "niveau_id": "1", "specialite_id": "1"})
    groupe = s.lister({})[0]
    s.ajouter_membre(ACTEUR, groupe["id"], "1")
    assert s.lister({})[0]["effectif"] == 1
    s.retirer_membre(ACTEUR, groupe["id"], s.membres(groupe["id"])[0])
    assert s.membres(groupe["id"]) == []
    s.ajouter_membre(ACTEUR, groupe["id"], "1")
    s.supprimer(ACTEUR, groupe)          # la suppression retire aussi les appartenances
    assert s.lister({}) == []


def test_ecrans_construits(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    ecrans = {s.cle: s for s in sections_pour(ContexteResponsable(ACTEUR))}
    for cle in ("listes", "matieres"):
        assert ecrans[cle].fabrique(page, lambda *a: None) is not None


def test_membres_en_deux_panneaux(base):
    from app_responsable.views.membres_view import EcranMembres
    from app_responsable.views.pedagogie_views import EcranGroupes
    from commun.repositories.pedagogie_repository import PedagogieRepository
    service = GroupesService()
    service.creer(ACTEUR, {"nom": "G1", "niveau_id": "1", "specialite_id": "1"})
    page = MagicMock()
    page.width, page.height = 1280, 650
    groupes = EcranGroupes(page, ContexteResponsable(ACTEUR), service, PedagogieRepository())
    groupe = service.lister({})[0]
    ecran = EcranMembres(page, ContexteResponsable(ACTEUR), service, groupe, groupes._config_membres(groupe), lambda e: None)
    assert ecran.construire() is not None
    ecran.disponibles.selectionner("tout")
    ecran.ajouter(sorted(ecran.disponibles.choisis))
    assert [m["matricule"] for m in ecran.membres.etudiants] == ["0001"] and ecran.disponibles.etudiants == []
    ecran.membres.basculer(1)
    ecran.retirer([1])
    assert ecran.membres.etudiants == [] and len(ecran.disponibles.etudiants) == 1

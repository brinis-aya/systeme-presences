"""Semaine type du Responsable : écritures, conflits, génération des séances datées, écran."""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from app_responsable.services.seances_service import SeancesService
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories import pedagogie_repository
from commun.repositories.planning import generer_seances

ACTEUR = CompteResponsable(id=9, username="resp", nom="R", prenom="R", email=None)
MAINTENANT = datetime(2026, 12, 28, 7, 0)          # un lundi

JEU = """
INSERT INTO personne(idpersonne,nom,prenom) VALUES (2,'Benali','Karim'),(9,'R','R');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (2,'karim','x','ACTIF'),(9,'resp','x','ACTIF');
INSERT INTO enseignant(idpersonne) VALUES (2); INSERT INTO responsabledepartement VALUES (9);
INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
INSERT INTO liste VALUES (1,'G1',1,1); INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'TD1','TD');
"""
VALEURS = {"jour": "Lundi", "heure_debut": "08:00", "heure_fin": "09:30", "enseignant_id": "2", "matiere_id": "1",
           "salle_id": "1", "type_id": "1", "liste_id": "1"}


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))

    class Horloge(datetime):
        @classmethod
        def now(cls, tz=None):
            return MAINTENANT
    monkeypatch.setattr(pedagogie_repository, "datetime", Horloge)


def dates():
    cx = connecter()
    lignes = [r[0] for r in cx.execute("SELECT date FROM seance ORDER BY date")]
    cx.close()
    return lignes


def test_semaine_type_genere_des_seances_datees(base):
    SeancesService().creer(ACTEUR, VALEURS)
    assert dates() == ["2026-12-28", "2027-01-04"]
    assert generer_seances(MAINTENANT) == 0                               # pas de doublon
    generer_seances(datetime(2027, 1, 5, 12, 0))                          # la semaine suivante s'ajoute
    assert dates() == ["2026-12-28", "2027-01-04", "2027-01-11"]


def test_conflit_modification_suppression(base):
    s = SeancesService()
    s.creer(ACTEUR, VALEURS)
    with pytest.raises(ErreurMetier):
        s.creer(ACTEUR, VALEURS)
    ligne = s.lister({})[0]
    s.modifier(ACTEUR, ligne, VALEURS | {"jour": "Mardi"})
    assert dates() == ["2026-12-29", "2027-01-05"]
    s.supprimer(ACTEUR, s.lister({})[0])
    assert dates() == [] and s.lister({}) == []


def test_ecran(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    SeancesService().creer(ACTEUR, VALEURS)
    ecrans = {s.cle: s for s in sections_pour(ContexteResponsable(ACTEUR))}
    assert ecrans["emplois_du_temps"].fabrique(page, lambda *a: None) is not None
    assert ecrans["rapports"].fabrique(page, lambda *a: None) is not None

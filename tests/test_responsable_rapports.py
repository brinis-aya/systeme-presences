"""Rapports et niveaux/spécialités du Responsable."""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from app_responsable.services import rapports_service
from app_responsable.services.rapports_service import RapportsService
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.models.compte import CompteResponsable

JEU = """
INSERT INTO personne(idpersonne,nom,prenom) VALUES (1,'Amrani','Sara'),(2,'Benali','Karim');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'sara','x','ACTIF'),(2,'karim','x','ACTIF');
INSERT INTO personne(idpersonne,nom,prenom) VALUES (9,'R','R');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (9,'r','x','ACTIF');
INSERT INTO responsabledepartement VALUES (9);
INSERT INTO etudiant VALUES (1,'0001'); INSERT INTO enseignant(idpersonne) VALUES (2);
INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
INSERT INTO liste VALUES (1,'G1',1,1); INSERT INTO appartenance VALUES (1,1);
INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'TD1','TD');
INSERT INTO seance(idseance,date,heuredebut,heurefin,type,etat,idenseignant,idsalle,idmatiere) VALUES
  (1,'2026-12-27','08:00','10:00','TD','TERMINEE',2,1,1),(2,'2026-12-28','08:00','10:00','TD','TERMINEE',2,1,1),
  (3,'2026-12-29','08:00','10:00','TD','ENSEIGNANT_ABSENT',2,1,1),(4,'2026-12-30','08:00','10:00','TD','PLANIFIEE',2,1,1);
INSERT INTO seanceliste(idseance,idliste) VALUES (1,1),(2,1),(3,1),(4,1);
INSERT INTO presence(statut,idetudiant,idseance) VALUES ('PRESENT',1,1),('ABSENT',1,2),('ABSENT',1,3),('ABSENT',1,4);
"""


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    monkeypatch.setattr(rapports_service, "maintenant", lambda: datetime(2026, 12, 28, 12, 0))


def test_taux_de_presence(base):
    s = RapportsService()
    assert len(s.feuilles({})) == 2                      # ni enseignant absent, ni absence d'une séance non terminée
    for par in ("etudiant", "matiere", "groupe"):
        assert s.taux(par, {})[0]["taux"] == "50 %"
    assert s.feuilles({"groupe": "1", "du": "28/12/2026"})[0]["statut_libelle"] == "Absent"


def test_occupation(base):
    ligne = RapportsService().occupation({"du": "27/12/2026", "au": "31/12/2026", "ouverture": "8"})[0]
    assert (ligne["heures"], ligne["ouverture"], ligne["taux"]) == (8.0, 40.0, "20 %")


def test_toutes_les_sections_ont_un_ecran(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    compte = CompteResponsable(id=9, username="r", nom="R", prenom="R", email=None)
    for section in sections_pour(ContexteResponsable(compte)):
        assert section.fabrique and section.fabrique(page, lambda *a: None) is not None, section.cle

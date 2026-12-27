"""Écrans de consultation du Responsable sur le schéma commun."""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from app_responsable.services import consultation_service
from app_responsable.services.consultation_service import ConsultationService
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.models.compte import CompteResponsable

JEU = """
INSERT INTO personne(idpersonne,nom,prenom,email) VALUES (1,'Amrani','Sara','s@demo.dz'),(2,'Benali','Karim','k@demo.dz'),
  (3,'Cherif','Lina','l@demo.dz');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'sara','x','ACTIF'),(2,'karim','x','ACTIF'),
  (3,'lina','x','SUPPRIME');
INSERT INTO etudiant VALUES (1,'0001'),(3,'0003');
INSERT INTO enseignant(idpersonne) VALUES (2);
INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
INSERT INTO liste VALUES (1,'G1',1,1); INSERT INTO appartenance VALUES (1,1),(3,1);
INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'TD1','TD');
INSERT INTO seance(idseance,date,heuredebut,heurefin,type,etat,idenseignant,idsalle,idmatiere) VALUES
  (1,'2026-12-27','08:00','09:30','TD','TERMINEE',2,1,1),(2,'2026-12-28','08:00','09:30','TD','PLANIFIEE',2,1,1),
  (3,'2026-12-20','08:00','09:30','TD','ENSEIGNANT_ABSENT',2,1,1);
INSERT INTO presence(statut,idetudiant,idseance) VALUES ('EN_RETARD',1,1),('ABSENT',1,2),('ABSENT',1,3);
"""


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    monkeypatch.setattr(consultation_service, "maintenant", lambda: datetime(2026, 12, 27, 8, 30))


def test_etudiants_actifs_et_absences_evaluees(base):
    lignes = ConsultationService().etudiants()
    assert [(x["matricule"], x["niveau"], x["presents"], x["absents"], x["taux"]) for x in lignes] == [("0001", "M1", 1, 0, 100)]
    assert len(ConsultationService().historique_etudiant(1)) == 1


def test_enseignants_et_salles(base):
    enseignant = ConsultationService().enseignants()[0]
    assert (enseignant["seances"], enseignant["heures"], enseignant["absences"]) == (3, 3.0, 1)
    salle = ConsultationService().salles()[0]
    assert (salle["type"], salle["heures"], salle["statut"], salle["cours"]) == ("TD", 3.0, "Occupée", "Algo")


def test_ecrans_construits(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    compte = CompteResponsable(id=2, username="r", nom="R", prenom="R", email=None)
    ecrans = {s.cle: s for s in sections_pour(ContexteResponsable(compte))}
    for cle in ("etudiants", "enseignants", "salles"):
        assert ecrans[cle].fabrique(page, lambda *a: None) is not None

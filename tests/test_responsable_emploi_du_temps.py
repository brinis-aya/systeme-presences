"""Emploi du temps du Responsable : écritures, conflits, verrou, import, écran."""
from datetime import date, datetime
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.services import seances_service
from app_responsable.services.seances_service import SeancesService
from app_responsable.views.emploi_du_temps_view import EcranEmploiDuTemps
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable

ACTEUR = CompteResponsable(id=9, username="resp", nom="R", prenom="R", email=None)
SEMAINE = date(2027, 1, 3)

JEU = """
INSERT INTO personne(idpersonne,nom,prenom,email) VALUES (2,'Benali','Karim','k@demo.dz'),(3,'Haddad','Nadia','n@demo.dz'),(9,'R','R','r@demo.dz');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (2,'karim','x','ACTIF'),(3,'nadia','x','ACTIF'),(9,'resp','x','ACTIF');
INSERT INTO enseignant(idpersonne) VALUES (2),(3);
INSERT INTO responsabledepartement VALUES (9);
INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
INSERT INTO liste VALUES (1,'G1',1,1),(2,'G2',1,1);
INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'TD1','TD'),(2,'TD2','TD');
"""


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    monkeypatch.setattr(seances_service, "maintenant", lambda: datetime(2026, 12, 27, 12, 0))


def valeurs(**autres):
    return {"date_saisie": "04/01/2027", "heure_debut": "08:00", "heure_fin": "09:30", "matiere_id": "1", "type": "TD",
            "enseignant_id": "2", "salle_id": "1", "groupes_choisis": [1, 2]} | autres


def test_creer_modifier_supprimer(base):
    s = SeancesService()
    s.creer(ACTEUR, valeurs())
    ligne = s.lister(SEMAINE, {})[0]
    assert ligne["groupes_choisis"] == [1, 2] and ligne["modifiable"]
    s.modifier(ACTEUR, ligne, valeurs(heure_fin="10:00", groupes_choisis=[2]))
    ligne = s.lister(SEMAINE, {})[0]
    assert (ligne["heure_fin"], ligne["groupe"]) == ("10:00", "G2")
    s.supprimer(ACTEUR, ligne)
    assert s.lister(SEMAINE, {}) == []


@pytest.mark.parametrize("autres", [
    {"enseignant_id": "3", "groupes_choisis": [2]},        # même salle
    {"salle_id": "2", "groupes_choisis": [2]},             # même enseignant
    {"salle_id": "2", "enseignant_id": "3", "groupes_choisis": [1]},   # même groupe
])
def test_conflits_refuses(base, autres):
    s = SeancesService()
    s.creer(ACTEUR, valeurs(groupes_choisis=[1] if autres["groupes_choisis"] == [1] else [1, 2]))
    with pytest.raises(ErreurMetier, match="RG-11"):
        s.creer(ACTEUR, valeurs(**autres))


@pytest.mark.parametrize("jour", ["08/01/2027", "20/12/2026"])      # vendredi, passé
def test_dates_refusees(base, jour):
    with pytest.raises(ErreurMetier):
        SeancesService().creer(ACTEUR, valeurs(date_saisie=jour))


def test_seance_commencee_verrouillee(base, monkeypatch):
    s = SeancesService()
    s.creer(ACTEUR, valeurs())
    monkeypatch.setattr(seances_service, "maintenant", lambda: datetime(2027, 1, 4, 8, 10))
    ligne = s.lister(SEMAINE, {})[0]
    assert not ligne["modifiable"]
    with pytest.raises(ErreurMetier):
        s.supprimer(ACTEUR, ligne)


def test_import(base):
    ligne = {"date": "04/01/2027", "heure_debut": "08:00", "heure_fin": "09:30", "matiere": "Algo", "type": "TD",
             "enseignant": "karim", "salle": "TD1", "groupe": "G1"}
    autre = ligne | {"enseignant": "nadia", "salle": "TD2"}      # même groupe au même créneau
    s = SeancesService()
    apercu = s.analyser_import([ligne, autre])
    assert len(apercu.valides) == 1 and len(apercu.erreurs) == 1
    s.importer(ACTEUR, apercu)
    assert len(s.lister(SEMAINE, {})) == 1


def test_ecran_et_navigation(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    SeancesService().creer(ACTEUR, valeurs())
    ecran = EcranEmploiDuTemps(page, ContexteResponsable(ACTEUR))
    ecran.changer_semaine(1)
    assert len(ecran.ecran.lignes) == 1


def test_formulaire_et_ligne_verrouillee(base, monkeypatch):
    from app_responsable.views import emploi_du_temps_view
    from commun.utils.ecran_liste import Formulaire
    page = MagicMock()
    page.width, page.height = 1400, 900
    SeancesService().creer(ACTEUR, valeurs())
    ecran = EcranEmploiDuTemps(page, ContexteResponsable(ACTEUR))
    ecran.changer_semaine(1)
    formulaire = Formulaire(ecran.ecran, ecran.ecran.lignes[0])
    assert formulaire.valeurs()["groupes_choisis"] == ["1", "2"]
    assert formulaire.valeurs()["date_saisie"] == "04/01/2027"
    monkeypatch.setattr(seances_service, "maintenant", lambda: datetime(2027, 1, 5, 8, 0))
    ecran.ecran.actualiser()
    rangee = ecran.ecran.zone_tableau.content.controls[0].rows[0]
    assert rangee.cells[-1].content.__class__.__name__ == "Icon"

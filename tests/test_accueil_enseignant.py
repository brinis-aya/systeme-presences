"""Accueil de l'enseignant : données réelles, navigation des accès rapides."""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app_enseignant.main import Application
from app_enseignant.services import tableau_de_bord_service
from app_enseignant.views.tableau_de_bord_view import ACCES
from app_enseignant.navigation import CLES
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from tests.test_tableau_de_bord import par_cle, textes


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO personne(idpersonne,nom,prenom) VALUES (1,'Amrani','Sara'),(2,'Benali','Karim'),(9,'R','R');
        INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'s','x','ACTIF'),(2,'k','x','ACTIF'),(9,'r','x','ACTIF');
        INSERT INTO etudiant VALUES (1,'0001'); INSERT INTO enseignant(idpersonne) VALUES (2);
        INSERT INTO responsabledepartement VALUES (9);
        INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
        INSERT INTO liste VALUES (1,'G1',1,1); INSERT INTO appartenance VALUES (1,1);
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'M2','TP');
        INSERT INTO seance(idseance,date,heuredebut,heurefin,type,etat,idenseignant,idsalle,idmatiere)
          VALUES (1,'2026-12-27','08:00:00','09:30:00','TP','TERMINEE',2,1,1);
        INSERT INTO seanceliste(idseance,idliste) VALUES (1,1);
        INSERT INTO presence(statut,idetudiant,idseance) VALUES ('EN_RETARD',1,1);
        INSERT INTO notification(contenu,dateenvoi,type,statut,idseance,idresponsable)
          VALUES ('Salle vide','2026-12-27 08:30:00','ABSENCE_COLLECTIVE','NON_TRAITEE',1,9);
    """)
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    monkeypatch.setattr(tableau_de_bord_service, "maintenant", lambda: datetime(2026, 12, 27, 12, 0))


def test_accueil_sans_notifications(base):
    page = MagicMock()
    page.width, page.height = 1280, 650
    app = Application(page)
    app.ouvrir_session({"id": 2, "username": "k", "nom": "Benali", "prenom": "Karim", "email": None})
    racine = app.coque.construire()
    contenu = textes(racine)
    assert "Bonjour Karim Benali" in contenu and "Mon Emploi du Temps" not in contenu and "Mes absences" in contenu
    assert par_cle(racine, "carte-presents-valeur").value == "1"
    assert all(section in CLES for _, _, section in ACCES) and len(ACCES) == 6
    assert "Notifications" not in contenu and par_cle(racine, "bouton-notifications") is None


def test_entete_du_responsable(base):
    from app_responsable.main import Application as Responsable
    from commun.models.compte import CompteResponsable
    page = MagicMock()
    page.width, page.height = 1280, 650
    app = Responsable(page)
    app.ouvrir_session(CompteResponsable(id=9, username="r", nom="R", prenom="R", email=None))
    racine = app.coque.construire()
    contenu = textes(racine)
    assert "Bonjour Monsieur le Responsable" in contenu and par_cle(racine, "date-du-jour") is not None
    assert not any("Mis à jour" in t or "Synchronisation" in t for t in contenu)
    assert par_cle(racine, "pastille-notifications").content.value == "1"
    app.coque.naviguer("notifications")
    assert par_cle(app.coque.construire(), "titre-section").value == "Notifications"

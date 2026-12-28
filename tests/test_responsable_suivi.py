"""Notifications, PV, corrections, seuils et profil du Responsable sur le schéma commun."""
from unittest.mock import MagicMock

import pytest

from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from app_responsable.services.parametres_service import ParametresService
from app_responsable.services.profil_service import ProfilService
from app_responsable.services.suivi_service import SuiviService
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.metier import ErreurMetier
from commun.models.compte import CompteResponsable
from commun.repositories.serveur_local_repository import ServeurLocalRepository
from commun.utils.securite import hacher_mot_de_passe

ACTEUR = CompteResponsable(id=9, username="resp", nom="R", prenom="R", email=None)


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO personne(idpersonne,nom,prenom,email) VALUES (1,'Amrani','Sara','s@d.dz'),(2,'Benali','Karim','k@d.dz'),(9,'R','R','r@d.dz');
        INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (1,'sara','x','ACTIF'),(2,'karim','x','ACTIF'),(9,'resp','x','ACTIF');
        INSERT INTO etudiant VALUES (1,'0001'); INSERT INTO enseignant(idpersonne) VALUES (2);
        INSERT INTO responsabledepartement VALUES (9);
        INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'ISI');
        INSERT INTO liste VALUES (1,'G1',1,1); INSERT INTO appartenance VALUES (1,1);
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'TD1','TD');
        INSERT INTO seance(idseance,date,heuredebut,heurefin,type,etat,idenseignant,idsalle,idmatiere)
          VALUES (1,'2026-12-27','08:00','09:30','TD','TERMINEE',2,1,1);
        INSERT INTO seanceliste(idseance,idliste) VALUES (1,1);
        INSERT INTO presence(idpresence,statut,idetudiant,idseance) VALUES (1,'PRESENT',1,1);
        INSERT INTO correction(dateheure,ancienstatut,nouveaustatut,motif,idpresence,idenseignant)
          VALUES ('2026-12-27 10:00:00','ABSENT','PRESENT','badge oublié',1,2);
        INSERT INTO notification(contenu,dateenvoi,type,statut,idseance,idresponsable)
          VALUES ('Salle vide','2026-12-27 08:30:00','ABSENCE_COLLECTIVE','NON_TRAITEE',1,9);
        INSERT INTO procesverbal(datecreation,idseance,idresponsable) VALUES ('2026-12-27 08:30:00',1,9);
    """)
    cx.execute("UPDATE utilisateur SET motdepassehash = ? WHERE idpersonne = 9", (hacher_mot_de_passe("ancien-mdp-1"),))
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))


def test_suivi(base):
    s = SuiviService()
    ligne = s.notifications("pv_absence_collective")[0]
    assert (ligne["type_libelle"], ligne["statut"]) == ("PV d'absence collective", "Non traitée")
    s.traiter(ACTEUR, ligne)
    assert s.nb_non_traitees() == 0
    assert (s.pv()[0]["effectif"], s.pv()[0]["groupe"]) == (1, "G1")
    assert s.corrections("oublié")[0]["auteur"] == "Karim Benali"


def test_seuils_lus_par_le_serveur_local(base):
    s = ParametresService()
    s.enregistrer(ACTEUR, {"seuil_retard": "10", "delai_entree_enseignant": "15", "delai_enseignant_absent": "30",
                           "delai_salle_vide": "30", "delai_sortie_non_badgee": "10"})
    assert s.lire()["seuil_retard"] == 10 and s.lire()["modifie_par"] == "R R"
    seuils = ServeurLocalRepository().seuils()
    assert (seuils["retard"], seuils["sallesansetudiant"]) == (10, 30)


def test_profil(base):
    s = ProfilService()
    s.modifier(ACTEUR, "Nouveau", "Nom", "n@d.dz")
    assert s.lire(ACTEUR)["nom"] == "Nouveau"
    with pytest.raises(ErreurMetier):
        s.modifier(ACTEUR, "a", "b", "s@d.dz")           # e-mail d'un autre compte
    s.changer_mot_de_passe(ACTEUR, "ancien-mdp-1", "nouveau-mdp-1", "nouveau-mdp-1")


def test_ecrans(base):
    page = MagicMock()
    page.width, page.height = 1400, 900
    ecrans = {s.cle: s for s in sections_pour(ContexteResponsable(ACTEUR))}
    for cle in ("notifications", "pv", "historique_corrections", "parametres", "profil"):
        assert ecrans[cle].fabrique(page, lambda *a: None) is not None

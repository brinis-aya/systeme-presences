"""Fiche de présence : historique d'une séance, statuts P/R/A, modification journalisée."""
from datetime import datetime

import pytest

from app_enseignant.controllers.fiche_presence_controller import FichePresenceController
from app_enseignant.repositories.fiche_presence_repository import FichePresenceRepository
from app_enseignant.services.fiche_presence_service import FichePresenceService
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
            (1,'MEKEMECHE','Aya','a@x.dz','a_1','h'),(2,'C','D','c@x.dz','c_2','h');
        INSERT INTO etudiant VALUES (10,'0011537211','BENALI','Sara',1,1),
            (11,'0008737525','AMRANI','Omar',1,1),(12,'0000000012','ZIANI','Lina',1,1);
        INSERT INTO liste VALUES (1,'M1 ISI G1',1,1), (2,'AUTRE',1,1);
        INSERT INTO liste_etudiant VALUES (1,10),(1,11),(1,12);
        INSERT INTO seance VALUES (1,'Lundi','08:00','09:30',1,1,1,1,1),(2,'Mardi','08:00','09:30',2,1,1,1,2);
        INSERT INTO rapport(id,nom,date_saisie,statut,seance_id,matiere_id,liste_id) VALUES
            (1,'R1','2026-10-05 08:01:00','SAISI_SEMAINE',1,1,1),
            (2,'R2','2026-10-12 08:02:00','SAISI_SEMAINE',1,1,1),
            (3,'R3','2026-10-12 08:02:00','SAISI_SEMAINE',2,1,2);
        INSERT INTO presence VALUES (1,10,'present'),(1,11,'absent'),(2,10,'retard'),(2,11,'present');
        INSERT INTO presence_detail(rapport_id,etudiant_id,minutes_retard,heure_badge) VALUES (2,10,12,'2026-10-12 08:12:00');
    """)
    cx.commit()
    cx.close()
    return chemin


def controleur(id_enseignant=1):
    horloge = lambda: datetime(2026, 11, 2, 9, 30, 0)
    return FichePresenceController(id_enseignant, FichePresenceService(FichePresenceRepository(horloge=horloge)))


def cellule(fiche, id_etudiant, id_rapport):
    ligne = next(l for l in fiche.lignes if l.etudiant_id == id_etudiant)
    return next(c for c in ligne.cellules if c.rapport_id == id_rapport)


def test_fiche_colonnes_dates_et_etudiants_tries(base):
    f = controleur().charger_fiche(1)
    assert [c.date for c in f.colonnes] == ["2026-10-05", "2026-10-12"]
    assert [l.nom for l in f.lignes] == ["AMRANI", "BENALI", "ZIANI"]
    assert f.seance.groupe == "M1 ISI G1" and f.seance.matiere == "Algo"


def test_statuts_minutes_et_implicite(base):
    f = controleur().charger_fiche(1)
    assert cellule(f, 10, 1).statut == "present" and cellule(f, 10, 1).source == "badge"
    r = cellule(f, 10, 2)
    assert (r.statut, r.minutes_retard) == ("retard", 12)
    assert cellule(f, 11, 1).statut == "absent" and not cellule(f, 11, 1).implicite
    z = cellule(f, 12, 1)                                   # aucune ligne en base : absent implicite
    assert z.statut == "absent" and z.implicite


def test_totaux_et_taux(base):
    f = controleur().charger_fiche(1)
    sara = next(l for l in f.lignes if l.etudiant_id == 10)
    assert (sara.nb_present, sara.nb_retard, sara.nb_absent, sara.taux_presence) == (1, 1, 0, 100.0)
    omar = next(l for l in f.lignes if l.etudiant_id == 11)
    assert (omar.nb_present, omar.nb_absent, omar.taux_presence) == (1, 1, 50.0)
    lina = next(l for l in f.lignes if l.etudiant_id == 12)
    assert lina.nb_absent == 2 and lina.taux_presence == 0.0


def test_seance_d_un_autre_enseignant_refusee(base):
    with pytest.raises(ValueError):
        controleur(1).charger_fiche(2)
    with pytest.raises(ValueError):
        controleur(1).modifier_presence(2, 3, 10, "absent")


def test_passer_present_en_absent_est_journalise(base):
    c = controleur()
    assert c.modifier_presence(1, 1, 10, "absent", motif="  erreur de badge ") is True
    f = c.charger_fiche(1)
    assert cellule(f, 10, 1).statut == "absent" and cellule(f, 10, 1).source == "manuel"
    (e,) = c.charger_journal(1)
    assert (e.ancien_statut, e.nouveau_statut, e.motif) == ("present", "absent", "erreur de badge")
    assert e.enseignant == "Aya MEKEMECHE" and e.date_modification == "2026-11-02 09:30:00"
    assert e.date_seance == "2026-10-05" and e.nom == "BENALI"


def test_passer_en_retard_avec_minutes(base):
    c = controleur()
    c.modifier_presence(1, 1, 11, "retard", minutes_retard=7)
    r = cellule(c.charger_fiche(1), 11, 1)
    assert (r.statut, r.minutes_retard, r.source) == ("retard", 7, "manuel")
    (e,) = c.charger_journal(1, id_etudiant=11)
    assert (e.ancien_statut, e.nouveau_statut, e.nouveau_minutes) == ("absent", "retard", 7)


def test_retard_vers_present_efface_les_minutes(base):
    c = controleur()
    c.modifier_presence(1, 2, 10, "present", minutes_retard=99)    # minutes ignorées hors retard
    r = cellule(c.charger_fiche(1), 10, 2)
    assert (r.statut, r.minutes_retard) == ("present", None)
    (e,) = c.charger_journal(1)
    assert (e.ancien_statut, e.ancien_minutes, e.nouveau_minutes) == ("retard", 12, None)


def test_absent_implicite_devient_present_cree_la_ligne(base):
    c = controleur()
    assert c.modifier_presence(1, 1, 12, "present") is True
    f = c.charger_fiche(1)
    assert not cellule(f, 12, 1).implicite and cellule(f, 12, 1).statut == "present"
    (e,) = c.charger_journal(1)
    assert e.ancien_statut == "absent"


def test_aucun_changement_ni_journal(base):
    c = controleur()
    assert c.modifier_presence(1, 1, 10, "present") is False
    assert c.modifier_presence(1, 2, 10, "retard", minutes_retard=12) is False
    assert c.modifier_presence(1, 1, 12, "absent") is False        # absent implicite : rien à changer
    assert c.charger_journal(1) == ()


@pytest.mark.parametrize("minutes", [None, 0, -3, 601, 5.5, "10", True])
def test_retard_exige_des_minutes_valides(base, minutes):
    with pytest.raises(ValueError):
        controleur().modifier_presence(1, 1, 10, "retard", minutes_retard=minutes)
    assert controleur().charger_journal(1) == ()


def test_statut_invalide_et_entrees_incoherentes(base):
    c = controleur()
    with pytest.raises(ValueError):
        c.modifier_presence(1, 1, 10, "en retard")
    with pytest.raises(ValueError):
        c.modifier_presence(1, 3, 10, "absent")        # rapport d'une autre séance
    with pytest.raises(ValueError):
        c.modifier_presence(1, 1, 999, "absent")       # étudiant hors groupe
    assert c.charger_journal(1) == ()


def test_ajouter_la_seance_du_jour(base):
    c = controleur()
    id_rapport = c.ajouter_seance_du_jour(1)
    assert c.ajouter_seance_du_jour(1) == id_rapport    # pas de doublon le même jour
    f = c.charger_fiche(1)
    assert [col.date for col in f.colonnes][-1] == "2026-11-02" and len(f.colonnes) == 3
    assert all(cellule(f, e, id_rapport).implicite for e in (10, 11, 12))
    c.modifier_presence(1, id_rapport, 10, "present")
    assert cellule(c.charger_fiche(1), 10, id_rapport).statut == "present"
    with pytest.raises(ValueError):
        controleur(2).ajouter_seance_du_jour(1)


def test_les_presences_du_badge_ne_sont_pas_modifiees_par_la_lecture(base):
    controleur().charger_fiche(1)
    cx = connecter(base)
    assert cx.execute("SELECT COUNT(*) FROM presence").fetchone()[0] == 4
    assert cx.execute("SELECT COUNT(*) FROM presence_journal").fetchone()[0] == 0
    cx.close()
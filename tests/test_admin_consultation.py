"""UC28 (emplois du temps + import), UC29 (journal des accès), UC03 / EF-33 (historiques) côté administrateur."""
import sqlite3

import pytest

from app_admin.contexte import ContexteAdmin
from app_admin.services.communs import ErreurMetier, lire_date
from app_admin.services.consultation_service import ConsultationService
from app_admin.services.emploi_du_temps_service import EmploiDuTempsService, lire_heure
from app_admin.views.consultation import EcranHistorique, liste_emplois_du_temps, liste_journal
from commun.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from commun.repositories.historique_repository import HistoriqueRepository
from commun.repositories.journal_repository import JournalRepository
from tests.outils_admin import ADMIN, actions, fabrique
from tests.outils_ui import FaussePage, texte_bandeau


@pytest.fixture
def consultation(jeu):
    f = fabrique(jeu)
    jeu.executescript("""
        INSERT INTO salle VALUES (3,'Amphi B','AMPHITHEATRE');
        INSERT INTO pointcontrole VALUES (1,'PC-1',NULL,'ACTIF','x',1);
        INSERT INTO badge VALUES (1,'A1B2','2027-01-01',NULL,'ACTIF',10),(2,'C3D4','2027-01-01',NULL,'ACTIF',1);
        INSERT INTO tentativeacces(uid,dateheure,decision,motif,idbadge,idsalle,idpoint) VALUES
          ('A1B2','2027-01-05 08:01:00','AUTORISE',NULL,1,1,1),
          ('FFFF','2027-01-05 09:40:00','REFUSE','CARTE_INVALIDE',NULL,1,1),
          ('C3D4','2027-01-06 10:00:00','AUTORISE',NULL,2,3,1);
        INSERT INTO correction(dateheure,ancienstatut,nouveaustatut,motif,idpresence,idenseignant)
          VALUES ('2027-01-05 10:00:00','ABSENT','PRESENT','badge oublié',2,1);
        INSERT INTO historiqueaction(dateheure,action,detail,idutilisateur) VALUES ('2027-01-04 12:00:00','création : salle','Amphi B',90);
    """)
    jeu.commit()
    return ConsultationService(JournalRepository(f), HistoriqueRepository(f), EmploiDuTempsRepository(f))


@pytest.fixture
def edt(jeu):
    jeu.executescript("""
        INSERT INTO salle VALUES (2, 'S2', 'TD');
        INSERT INTO matiere VALUES (2, 'Réseaux');
        INSERT INTO personne VALUES (2, 'C', 'D', 'c@x.dz', NULL);
        INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut) VALUES (2, 'c_2', 'h', 'ACTIF');
        INSERT INTO enseignant VALUES (2, NULL);
        INSERT INTO liste VALUES (2, 'L3_ISI', 1, 1);
    """)
    jeu.commit()
    return EmploiDuTempsService(EmploiDuTempsRepository(fabrique(jeu)))


def ligne(**kw):
    return {"date": "05/01/2027", "heure_debut": "08:00", "heure_fin": "09:30", "matiere": "Algo", "type": "Cours",
            "enseignant": "a_1", "salle": "M1", "groupe": "M1_ISI"} | kw


# ---------- journal des accès (UC29) ---------------------------------------------------------------
def test_journal_filtres(consultation):
    tout = consultation.journal()
    assert [l["uid"] for l in tout] == ["C3D4", "FFFF", "A1B2"]          # plus récent d'abord
    assert tout[1]["personne"] == "Carte inconnue" and tout[1]["decision"] == "Refusé" and (tout[1]["motif"], tout[0]["type_personne"]) == ("Carte invalide", "Enseignant")
    assert [l["uid"] for l in consultation.journal(salle="M1")] == ["FFFF", "A1B2"]
    assert [l["uid"] for l in consultation.journal(du="06/01/2027")] == ["C3D4"]
    assert [l["uid"] for l in consultation.journal(au="2027-01-05", decision="AUTORISE")] == ["A1B2"]
    assert [l["uid"] for l in consultation.journal(personne="n1")] == ["A1B2"]
    assert [l["uid"] for l in consultation.journal(personne="ffff")] == ["FFFF"]
    assert consultation.salles_du_journal() == [("Amphi B", "Amphi B"), ("M1", "M1")]


def test_dates_invalides(consultation):
    assert lire_date("5/1/2027", "Date") == "2027-01-05" and lire_date("", "Date") == ""
    with pytest.raises(ErreurMetier, match="Date de début invalide"):
        consultation.journal(du="31/02/2027")
    with pytest.raises(ErreurMetier, match="après la date de fin"):
        consultation.journal(du="07/01/2027", au="05/01/2027")


def test_journal_et_historiques_immuables(consultation, jeu):
    for table in ("tentativeacces", "correction", "historiqueaction"):
        with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être"):
            jeu.execute(f"UPDATE {table} SET dateheure = 'x'")
        with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être"):
            jeu.execute(f"DELETE FROM {table}")


def test_historiques(consultation):
    c = consultation.corrections()
    assert len(c) == 1 and (c[0]["ancien_statut"], c[0]["nouveau_statut"], c[0]["motif"]) == ("Absent", "Présent", "badge oublié")
    assert consultation.corrections(enseignant_id="1", seance="algo", date_="05/01/2027") == c and c[0]["seance"] == "Algo COURS M1_ISI"
    assert consultation.corrections(enseignant_id="2") == []
    assert consultation.enseignants() == [(1, "B A")]
    assert [(a["detail"], a["role"]) for a in consultation.actions(texte="amphi")] == [("Amphi B", "Administrateur")]
    assert consultation.actions(date_="05/01/2027") == []


def test_ecrans_lecture_seule(consultation):
    page = FaussePage()
    j = liste_journal(page, ContexteAdmin(ADMIN), consultation)
    j.construire()
    assert len(j.lignes) == 3 and not (j.config.creer or j.config.modifier or j.config.supprimer or j.config.importer)
    j.filtres["du"].value = "32/01/2027"
    j.actualiser()
    assert j.lignes == [] and "invalide" in texte_bandeau(j.bandeau)
    h = EcranHistorique(page, ContexteAdmin(ADMIN), consultation)
    assert h.ecran.config.nom == "Historique des corrections" and len(h.ecran.lignes) == 1
    h.choisir("actions")
    assert h.ecran.config.nom == "Historique des actions" and len(h.ecran.lignes) == 1


# ---------- emplois du temps (UC28) ---------------------------------------------------------------
def test_lister_et_filtrer(edt):
    tout = edt.lister()
    assert [(l["date"], l["jour"], l["horaire"], l["groupe"], l["enseignant"], l["etat"]) for l in tout] == [
        ("04/01/2027", "Lundi", "08:00 – 09:30", "M1_ISI (M1 / isi)", "B A", "Planifiée")]
    assert edt.lister(du="05/01/2027") == [] and len(edt.lister(du="04/01/2027", au="2027-01-04")) == 1
    assert edt.lister(salle_id="2") == [] and len(edt.lister(groupe_id="1", enseignant_id="1", salle_id="1")) == 1
    assert edt.choix("groupe") == [(2, "L3_ISI"), (1, "M1_ISI")]


def test_import_valide_et_trace(edt, jeu):
    ap = edt.analyser_import([ligne(), ligne(date="2027-01-06", heure_debut="8h", heure_fin="9h30", type="td", enseignant="C@X.DZ", salle="s2")])
    assert ap.erreurs == [] and len(ap.valides) == 2
    assert edt.importer(ADMIN, ap) == "2 séance(s) importée(s)."
    assert jeu.execute("SELECT COUNT(*) FROM seance").fetchone()[0] == 3
    assert actions(jeu)[-1] == ("import : emploi du temps", "2 séance(s)")
    assert edt.analyser_import([ligne()]).ignorees == ["Ligne 2 : séance déjà présente (05/01/2027 08:00-09:30 Algo, M1_ISI)."]
    assert jeu.execute("SELECT heuredebut, heurefin FROM seance WHERE idseance = 3").fetchone()[:] == ("08:00:00", "09:30:00")


def test_import_repete_chaque_semaine_et_plusieurs_groupes(edt, jeu):
    ap = edt.analyser_import([ligne(date="28/12/2026", jusqu_au="18/01/2027", groupe="M1_ISI + l3_isi", salle="S2", enseignant="c_2")])
    assert [v["date"] for v in ap.valides] == ["2026-12-28", "2027-01-04", "2027-01-11", "2027-01-18"]
    edt.importer(ADMIN, ap)
    assert edt.lister(groupe_id="2")[0]["groupe"] == "L3_ISI (L3 / isi), M1_ISI (M1 / isi)" and len(edt.lister(groupe_id="1")) == 5
    ap = edt.analyser_import([ligne(date="28/12/2026", jusqu_au="04/01/2027")])        # la 2e semaine tombe sur la séance existante
    assert len(ap.valides) == 1 and len(ap.ignorees) == 1
    assert "un an au plus" in edt.analyser_import([ligne(jusqu_au="01/01/2027")]).erreurs[0]


def test_import_conflits_rg11(edt):
    ap = edt.analyser_import([
        ligne(date="04/01/2027", heure_debut="09:00", heure_fin="10:00", groupe="L3_ISI", enseignant="c_2"),  # salle M1 occupée lundi 8h-9h30
        ligne(date="04/01/2027", heure_debut="09:00", heure_fin="10:00", salle="S2", groupe="L3_ISI"),        # enseignant a_1 occupé
        ligne(date="07/01/2027", salle="S2"),
        ligne(date="07/01/2027", heure_debut="09:00", heure_fin="11:00", enseignant="c_2", groupe="L3_ISI", salle="S2"),  # conflit avec la ligne 4
        ligne(date="04/01/2027", heure_debut="09:30", heure_fin="11:00"),                                    # juste après : pas de conflit
    ])
    assert [e[:9] for e in ap.erreurs] == ["Ligne 2 :", "Ligne 3 :", "Ligne 5 :"]
    assert "la salle est déjà occupé(e) le 04/01/2027 de 08:00 à 09:30 (RG-11)" in ap.erreurs[0]
    assert "l'enseignant" in ap.erreurs[1] and "la salle" in ap.erreurs[2]
    assert len(ap.valides) == 2


def test_import_lignes_invalides(edt):
    ap = edt.analyser_import([ligne(date="Lundi"), ligne(heure_debut="25:00"), ligne(heure_debut="10:00"),
                              ligne(matiere="Chimie", salle="X"), ligne(groupe="")])
    assert "date « Lundi » invalide" in ap.erreurs[0]
    assert "heure invalide" in ap.erreurs[1] and "doit précéder" in ap.erreurs[2]
    assert "matiere « Chimie »" in ap.erreurs[3] and "salle « X »" in ap.erreurs[3]
    assert "colonne(s) vide(s) ou absente(s) : groupe" in ap.erreurs[4]
    assert ap.valides == [] and edt.importer(ADMIN, ap) == "Aucune séance à importer."
    assert (lire_heure("8:05"), lire_heure("08h"), lire_heure("8:60")) == ("08:05", "08:00", None)


def test_ecran_emplois_du_temps(edt):
    page = FaussePage()
    e = liste_emplois_du_temps(page, ContexteAdmin(ADMIN), edt)
    e.construire()
    assert len(e.lignes) == 1 and e.config.importer and e.config.exporter and not (e.config.creer or e.config.modifier or e.config.supprimer)
    assert e.donnees_export()[1] == ["Date", "Jour", "Horaire", "Matière", "Type", "Enseignant", "Groupes", "Salle", "État"]
    e.filtres["salle"].value = "2"
    e.actualiser()
    assert e.lignes == []

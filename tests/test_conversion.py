"""Conversion d'une base à l'ancien format vers le schéma courant (mise_a_jour) : aucune donnée perdue en silence."""
import sqlite3
from datetime import date

import pytest

from commun.database import conversion, mise_a_jour
from commun.database.connexion import CHEMIN_PAR_DEFAUT, connecter, est_ancien_format, exiger_format_courant, minutes_manquantes
from commun.database.init_db import creer_base
from commun.database.migration.importer import SCHEMA_V1

LUNDI = date(2027, 1, 4)


@pytest.fixture
def ancienne(tmp_path):
    """Ancienne base avec les cas difficiles : identifiants qui se croisent, même login, étudiant sans groupe, salle sans type."""
    chemin = creer_base(tmp_path / "ancienne.db", schema=SCHEMA_V1)
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'L1'),(2,'M1'); INSERT INTO specialite VALUES (1,'isi'),(2,'ia');
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'S1'),(2,'S2'); INSERT INTO salle_type VALUES (2,'Amphithéâtre');
        INSERT INTO type_seance VALUES (3,'COUR');
        INSERT INTO responsable(id,username,mot_de_passe) VALUES (1,'admin','hr');
        INSERT INTO administrateur(id,username,mot_de_passe) VALUES (1,'admin','ha');
        INSERT INTO enseignant VALUES (1,'A','B','a@x.dz','a_1','he');
        INSERT INTO etudiant VALUES (1,'001','N1','P1',2,1),(2,'002','N2','P2',1,2),(3,'003','N3','P3',2,1);
        INSERT INTO etudiant_compte VALUES (1,'hc'); INSERT INTO etudiant_archive VALUES (3,'2026-12-01 00:00:00');
        INSERT INTO liste VALUES (7,'G1',2,1); INSERT INTO liste_etudiant VALUES (7,1),(7,3);
        INSERT INTO agent(id,nom,prenom,telephone,fonction) VALUES (1,'Ag','Ali','0550','ménage');
        INSERT INTO point_controle(id,identifiant,description,salle_id,actif,cle_hash) VALUES (5,'PC-1','Porte',1,1,'k');
        INSERT INTO badge(uid,etudiant_id,actif,associe_le,desactive_le) VALUES ('AA',1,0,'2026-11-01 08:00:00','2026-11-05 08:00:00');
        INSERT INTO badge(uid,enseignant_id,associe_le) VALUES ('AA',1,'2026-11-06 08:00:00');
        INSERT INTO badge(uid,agent_id,associe_le) VALUES ('BB',1,'2026-11-06 08:00:00');
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id) VALUES (4,'Mardi','08:00','09:30',1,1,1,3,7);
        INSERT INTO seance_jour(seance_id,date_seance,enseignant_arrive_le) VALUES (4,'2026-12-15','2026-12-15 08:01:00');
        INSERT INTO pointage(seance_id,date_seance,etudiant_id,entree,sortie,statut) VALUES (4,'2026-12-15',1,'2026-12-15 08:20:00','2026-12-15 09:30:00','en_retard');
        INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id) VALUES (1,'R1','R','2026-12-09 10:00:00','SAISI_SEMAINE',4,1,7);
        INSERT INTO presence VALUES (1,1,'present'),(1,3,'absent');
        INSERT INTO historique_action(horodatage,role,acteur_id,acteur,action,objet,detail) VALUES ('2026-12-01 09:00:00','administrateur',1,'admin','création','salle','S2');
        INSERT INTO journal_acces(horodatage,uid,type_personne,personne_id,salle_id,salle,point_controle_id,sens,decision,motif) VALUES
          ('2026-12-15 08:20:00','AA','etudiant',1,1,'S1',5,'entree','autorise','En retard'),('2026-12-15 08:20:30','AA','enseignant',1,1,'S1',5,'entree','autorise',NULL),
          ('2026-12-15 08:21:00','ZZ',NULL,NULL,1,'S1',5,'entree','refuse','Carte invalide'),
          ('2026-12-15 09:30:00','AA','enseignant',1,1,'S1',5,'sortie','autorise','Sortie');
        INSERT INTO historique_correction(horodatage,enseignant_id,auteur,seance_id,date_seance,etudiant_id,ancien_statut,nouveau_statut,motif)
          VALUES ('2026-12-16 09:00:00',1,'B A',4,'2026-12-15',1,'absent','en_retard','oubli');
        INSERT INTO notification(horodatage,type,message,seance_id,date_seance) VALUES ('2026-12-15 08:30:00','enseignant_absent','msg',4,'2026-12-15');
        CREATE TABLE note_perso(x); INSERT INTO note_perso VALUES (1),(2);
    """)
    cx.commit()
    cx.close()
    return chemin


def lignes(chemin, sql):
    cx = connecter(chemin)
    try:
        return [tuple(r) for r in cx.execute(sql)]
    finally:
        cx.close()


def test_conversion_complete(ancienne):
    texte = "\n".join(mise_a_jour.mettre_a_jour(ancienne, du=LUNDI, semaines=2))
    assert lignes(ancienne, "SELECT login, motdepassehash, statut FROM utilisateur ORDER BY idpersonne") == [
        ("admin", "ha", "ACTIF"), ("admin_responsable", "hr", "ACTIF"), ("a_1", "he", "ACTIF"),
        ("001", "hc", "ACTIF"), ("002", "NON_CONFIGURE", "ACTIF"), ("003", "NON_CONFIGURE", "SUPPRIME")]
    assert lignes(ancienne, "SELECT e.matricule, v.niveau, v.specialite FROM vueetudiant v JOIN etudiant e ON e.idpersonne = v.idetudiant ORDER BY 1") == [
        ("001", "M1", "isi"), ("002", "L1", "ia"), ("003", "M1", "isi")]                 # 002 n'avait pas de groupe
    assert lignes(ancienne, "SELECT nom, type FROM salle ORDER BY nom") == [("S1", "TD"), ("S2", "AMPHITHEATRE")]
    assert lignes(ancienne, "SELECT b.uid, b.statut, p.nom FROM badge b JOIN personne p USING(idpersonne) ORDER BY uid") == [("AA", "ACTIF", "A"), ("BB", "ACTIF", "Ag")]
    # deux semaines à venir + les deux dates qui ont des présences (le rapport du mercredi 9 concerne la séance du mardi 8)
    assert lignes(ancienne, "SELECT date, heuredebut, type, etat, heurearriveeenseignant FROM seance ORDER BY date") == [
        ("2026-12-08", "08:00:00", "COURS", "TERMINEE", None), ("2026-12-15", "08:00:00", "COURS", "TERMINEE", "08:01:00"),
        ("2027-01-05", "08:00:00", "COURS", "PLANIFIEE", None), ("2027-01-12", "08:00:00", "COURS", "PLANIFIEE", None)]
    assert lignes(ancienne, "SELECT s.date, e.matricule, pr.statut, pr.dureeeffective FROM presence pr JOIN seance s USING(idseance) "
                            "JOIN etudiant e ON e.idpersonne = pr.idetudiant ORDER BY 1, 2") == [
        ("2026-12-08", "001", "PRESENT", None), ("2026-12-08", "003", "ABSENT", None), ("2026-12-15", "001", "EN_RETARD", "01:10:00")]
    assert lignes(ancienne, "SELECT decision, motif, idbadge IS NOT NULL FROM tentativeacces ORDER BY idacces") == [
        ("AUTORISE", None, 0), ("AUTORISE", None, 1), ("REFUSE", "CARTE_INVALIDE", 0)]                    # AA était alors à l'étudiant
    assert lignes(ancienne, "SELECT u.login, h.action, h.detail FROM historiqueaction h JOIN utilisateur u ON u.idpersonne = h.idutilisateur") == [("admin", "création : salle", "S2")]
    assert lignes(ancienne, "SELECT ancienstatut, nouveaustatut FROM correction") == [("ABSENT", "EN_RETARD")]
    assert lignes(ancienne, "SELECT type, contenu FROM notification") == [("ENSEIGNANT_ABSENT", "msg")]
    for attendu in ("« admin_responsable »", "salle « S1 »", "« L1 ia (à affecter) »", "fonction", "rapport (code, nom, statut) : 1 ligne", "badge : 1 ligne", "journal_acces : 1 ligne",
                    "note_perso : 2 ligne", "sans mot de passe", "sans e-mail"):
        assert attendu in texte, attendu


def test_relance_sans_effet_et_complements_remis(ancienne):
    mise_a_jour.mettre_a_jour(ancienne, du=LUNDI)
    cx = connecter(ancienne)
    cx.execute("DROP TRIGGER correction_sans_suppression")
    cx.commit()
    avant = cx.execute("SELECT COUNT(*) FROM seance").fetchone()[0]
    assert len(mise_a_jour.mettre_a_jour(ancienne)) == 1
    assert "ignorés" in mise_a_jour.mettre_a_jour(ancienne, semaines=14)[1]
    assert cx.execute("SELECT COUNT(*) FROM seance").fetchone()[0] == avant
    assert cx.execute("SELECT 1 FROM sqlite_master WHERE name = 'correction_sans_suppression'").fetchone()
    cx.close()


def test_echec_laisse_la_base_d_origine(ancienne, monkeypatch):
    monkeypatch.setattr(conversion.Conversion, "groupes", lambda self: (_ for _ in ()).throw(RuntimeError("panne")))
    with pytest.raises(RuntimeError):
        mise_a_jour.mettre_a_jour(ancienne)
    assert lignes(ancienne, "SELECT COUNT(*) FROM liste_etudiant") == [(2,)]


def test_refuse_si_une_application_utilise_la_base(ancienne):
    ouverte = connecter(ancienne)
    ouverte.execute("INSERT INTO matiere VALUES (2,'Écrite entre-temps')")
    ouverte.commit()
    with pytest.raises((RuntimeError, OSError)):
        mise_a_jour.mettre_a_jour(ancienne)
    assert ouverte.execute("SELECT COUNT(*) FROM matiere").fetchone()[0] == 2
    ouverte.close()


def test_sauvegarde_et_message_au_lancement(ancienne, monkeypatch):
    monkeypatch.setenv("PRESENCES_DB", str(ancienne))
    with pytest.raises(SystemExit, match="commun.database.mise_a_jour"):
        exiger_format_courant()
    copie = mise_a_jour.sauvegarder(ancienne)
    mise_a_jour.mettre_a_jour(ancienne)
    exiger_format_courant()
    cx = connecter(copie)
    assert est_ancien_format(cx)                                          # la sauvegarde garde l'original
    cx.close()


@pytest.mark.skipif(not CHEMIN_PAR_DEFAUT.exists(), reason="data/presences.db absente")
def test_conversion_de_la_base_reelle_sur_une_copie(tmp_path):
    copie = tmp_path / "copie.db"
    src, dst = sqlite3.connect(CHEMIN_PAR_DEFAUT), sqlite3.connect(copie)
    src.backup(dst)
    src.close(), dst.close()
    def compter():
        return [lignes(copie, f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("etudiant", "enseignant", "salle", "matiere", "niveau", "specialite")]
    avant = compter()
    mise_a_jour.mettre_a_jour(copie)
    assert compter() == avant
    assert lignes(copie, "PRAGMA integrity_check") == [("ok",)] and lignes(copie, "PRAGMA foreign_key_check") == []


def test_colonnes_de_correction_ajoutees_une_seule_fois(tmp_path):
    """Base convertie avant l'ajout des minutes de correction : complétée sans perte, rejouable."""
    chemin = creer_base(tmp_path / "base.db")
    cx = connecter(chemin)
    cx.executescript("DROP TABLE correction; CREATE TABLE correction (idcorrection INTEGER PRIMARY KEY, idpresence INTEGER);")
    cx.execute("INSERT INTO matiere VALUES (1, 'Algo')")
    cx.commit()
    assert minutes_manquantes(cx) == ["ancienminutes", "nouveauminutes"]
    for _ in range(2):
        mise_a_jour.mettre_a_jour(chemin)
        assert minutes_manquantes(cx) == []
    assert cx.execute("SELECT nom FROM matiere").fetchone()[0] == "Algo"
    cx.close()

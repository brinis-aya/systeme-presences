"""Étudiants du Responsable : dépôt SQL, règles du service, export Excel et écran. Base de test fictive."""
from datetime import datetime

import flet as ft
import pytest
from openpyxl import load_workbook

from app_responsable.services.etudiant_service import ErreurEtudiant, EtudiantService, regle_matricule
from app_responsable.views.etudiants_view import EcranEtudiants
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.repositories.etudiant_repository import EtudiantRepository
from tests.outils_ui import FaussePage, texte_bandeau
from tests.test_coque import textes


@pytest.fixture
def chemin(tmp_path):
    p = creer_base(tmp_path / "etu.db")
    cx = connecter(p)
    cx.executescript("""
        INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite(id,nom) VALUES (1,'ISI'),(2,'Réseau');
        INSERT INTO matiere(id,nom) VALUES (1,'Algo');
        INSERT INTO salle(id,nom) VALUES (1,'B2');
        INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES (1,'A','B','a@x.dz','a_1','h');
        INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES
            (10,'0011537211','Dupont','Alice',2,1),
            (11,'0008737525','Martin','Bob',1,2),
            (12,'7','Durand','Carl',2,1);
        INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1_ISI',2,1);
        INSERT INTO liste_etudiant VALUES (1,10),(1,12);
        INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id)
            VALUES (1,'R1','Rapport 1','2026-01-05 08:00:00','SAISI_SEMAINE',NULL,1,1);
        INSERT INTO presence VALUES (1,10,'present');
    """)
    cx.commit()
    cx.close()
    return p


def service(chemin):
    return EtudiantService(fabrique_connexion=lambda: connecter(chemin))


def noms(etudiants):
    return [f"{e.nom} {e.prenom}" for e in etudiants]


def etudiant(svc, nom):
    return next(e for e in svc.lister() if e.nom == nom)


# ----- règles ------------------------------------------------------------------
def test_matricule_chiffres_obligatoire_et_non_impose_en_longueur():
    assert regle_matricule(" 0011537211 ") == "0011537211"
    assert regle_matricule("7") == "7"                         # fiche existante à un chiffre
    with pytest.raises(ErreurEtudiant, match="obligatoire"):
        regle_matricule("  ")
    with pytest.raises(ErreurEtudiant, match="chiffres"):
        regle_matricule("AB12")
    with pytest.raises(ErreurEtudiant, match="chiffres"):
        regle_matricule("12 34")


def test_liste_triee_et_recherche(chemin):
    svc = service(chemin)
    assert noms(svc.lister()) == ["Dupont Alice", "Durand Carl", "Martin Bob"]
    assert noms(svc.lister("0011")) == ["Dupont Alice"]
    assert noms(svc.lister("martin")) == ["Martin Bob"]
    assert noms(svc.lister("isi")) == ["Dupont Alice", "Durand Carl"]    # spécialité recherchée aussi
    assert svc.lister("%") == []


def test_ajout_valide(chemin):
    svc = service(chemin)
    svc.ajouter(matricule="123", nom="Benali", prenom="Yacine", niveau_id=1, specialite_id=2)
    assert "Benali Yacine" in noms(svc.lister())


def test_ajout_refuse_matricule_deja_pris(chemin):
    with pytest.raises(ErreurEtudiant, match="appartient déjà"):
        service(chemin).ajouter(matricule="7", nom="X", prenom="Y", niveau_id=1, specialite_id=1)


def test_ajout_refuse_niveau_ou_specialite_absents_ou_inconnus(chemin):
    svc = service(chemin)
    with pytest.raises(ErreurEtudiant, match="Choisissez un niveau"):
        svc.ajouter(matricule="5", nom="X", prenom="Y", niveau_id=None, specialite_id=1)
    with pytest.raises(ErreurEtudiant, match="n'existe pas"):
        svc.ajouter(matricule="5", nom="X", prenom="Y", niveau_id=99, specialite_id=1)


def test_nom_et_prenom_obligatoires(chemin):
    with pytest.raises(ErreurEtudiant, match="nom est obligatoire"):
        service(chemin).ajouter(matricule="5", nom=" ", prenom="Y", niveau_id=1, specialite_id=1)
    with pytest.raises(ErreurEtudiant, match="prénom est obligatoire"):
        service(chemin).ajouter(matricule="5", nom="X", prenom="", niveau_id=1, specialite_id=1)


def test_modifier_garde_son_matricule_et_refuse_celui_d_un_autre(chemin):
    svc = service(chemin)
    alice = etudiant(svc, "Dupont")
    svc.modifier(alice.id, matricule=alice.matricule, nom="Dupont", prenom="Alicia", niveau_id=1, specialite_id=2)
    assert "Dupont Alicia" in noms(svc.lister())
    with pytest.raises(ErreurEtudiant, match="appartient déjà"):
        svc.modifier(alice.id, matricule="7", nom="Dupont", prenom="Alicia", niveau_id=1, specialite_id=2)


def test_resume_suppression_indique_les_donnees_liees(chemin):
    svc = service(chemin)
    alice = svc.resume_suppression(etudiant(svc, "Dupont"))
    assert "1 liste" in alice and "1 présence enregistrée" in alice and "supprimées aussi" in alice
    assert "Aucune liste ni présence" in svc.resume_suppression(etudiant(svc, "Martin"))


def test_suppression_retire_aussi_listes_et_presences(chemin):
    svc = service(chemin)
    svc.supprimer(etudiant(svc, "Dupont"))
    assert "Dupont Alice" not in noms(svc.lister())
    cx = connecter(chemin)
    assert cx.execute("SELECT COUNT(*) FROM presence WHERE etudiant_id = 10").fetchone()[0] == 0
    assert cx.execute("SELECT COUNT(*) FROM liste_etudiant WHERE etudiant_id = 10").fetchone()[0] == 0
    cx.close()


def test_export_excel_conserve_les_zeros_et_respecte_le_filtre(chemin, tmp_path):
    svc = service(chemin)
    chemin_xlsx, nombre = svc.exporter(tmp_path / "exports", maintenant=datetime(2026, 12, 20, 16, 30, 5))
    assert nombre == 3 and chemin_xlsx.name == "etudiants_20261220_163005.xlsx"
    feuille = load_workbook(chemin_xlsx).active
    lignes = [[c.value for c in r] for r in feuille.iter_rows()]
    assert lignes[0] == ["Matricule", "Nom", "Prénom", "Niveau", "Spécialité"]
    assert lignes[1] == ["0011537211", "Dupont", "Alice", "M1", "ISI"]         # zéros de tête conservés
    _, filtres = svc.exporter(tmp_path / "exports", "martin", maintenant=datetime(2026, 12, 20, 16, 31, 0))
    assert filtres == 1


# ----- dépôt ---------------------------------------------------------------------
def test_depot_compte_les_dependances(chemin):
    repo = EtudiantRepository(fabrique_connexion=lambda: connecter(chemin))
    assert repo.compter_dependances(10) == (1, 1)
    assert repo.compter_dependances(11) == (0, 0)


# ----- écran ---------------------------------------------------------------------
def ecran(page, chemin, tmp_path):
    return EcranEtudiants(page, service(chemin), tmp_path / "exports")


def test_ecran_affiche_et_filtre(chemin, tmp_path):
    vue = ecran(FaussePage(), chemin, tmp_path)
    racine = vue.construire()
    assert "Dupont Alice" in textes(racine) and "Martin Bob" in textes(racine)
    vue._recherche.value = "martin"
    vue._sur_recherche()
    assert "Martin Bob" in textes(racine) and "Dupont Alice" not in textes(racine)


def test_formulaire_ajout_affiche_l_erreur_puis_enregistre(chemin, tmp_path):
    page = FaussePage()
    vue = ecran(page, chemin, tmp_path)
    vue.construire()
    vue._ouvrir_formulaire(None)
    dialogue = page.dialogue
    champs = dialogue.content.controls
    bandeau = champs[5]
    champs[0].value, champs[1].value, champs[2].value = "AB", "Benali", "Yacine"
    champs[3].value, champs[4].value = "1", "2"
    dialogue.actions[1].on_click(None)
    assert page.dialogue is dialogue and "chiffres" in texte_bandeau(bandeau)
    champs[0].value = "123"
    dialogue.actions[1].on_click(None)
    assert page.dialogue is None
    assert texte_bandeau(vue._bandeau) == "Étudiant ajouté."
    assert "Benali Yacine" in [f"{e.nom} {e.prenom}" for e in vue._service.lister()]


def test_suppression_passe_par_la_confirmation_avec_avertissement(chemin, tmp_path):
    page = FaussePage()
    vue = ecran(page, chemin, tmp_path)
    racine = vue.construire()
    vue._demander_suppression(etudiant(vue._service, "Dupont"))
    assert "1 présence enregistrée" in page.dialogue.content.value
    assert "Dupont Alice" in textes(racine)                     # rien supprimé avant confirmation
    page.dialogue.actions[1].on_click(None)
    assert "Dupont Alice" not in textes(racine)
    assert texte_bandeau(vue._bandeau) == "« Alice Dupont » supprimé."


def test_export_depuis_l_ecran(chemin, tmp_path):
    page = FaussePage()
    vue = ecran(page, chemin, tmp_path)
    vue.construire()
    vue._exporter()
    assert "3 étudiant(s) exporté(s)" in texte_bandeau(vue._bandeau)
    assert list((tmp_path / "exports").glob("etudiants_*.xlsx"))


def test_schema_postgres_donne_une_identite_a_chaque_colonne_id():
    """Régression : sans identité, PostgreSQL n'attribue pas d'id et tout INSERT échoue."""
    import re
    from pathlib import Path
    from commun.database.identifiants_pg import TABLES_AUTO_ID
    texte = Path("commun/database/schema_postgres.sql").read_text(encoding="utf-8")
    for table in TABLES_AUTO_ID:
        bloc = re.search(rf"CREATE TABLE {table} \((.*?)\n\);", texte, re.S).group(1)
        assert re.search(r"\bid\s+INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY", bloc), table


def test_erreur_non_doublon_n_est_pas_presentee_comme_un_doublon(chemin):
    from commun.repositories.referentiel_repository import violation_d_unicite
    import sqlite3
    assert violation_d_unicite(sqlite3.IntegrityError("UNIQUE constraint failed: etudiant.matricule"))
    assert not violation_d_unicite(sqlite3.IntegrityError("NOT NULL constraint failed: etudiant.nom"))

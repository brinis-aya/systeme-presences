"""Tests du schéma SQLite : structure, contraintes, suppressions, concurrence."""
import sqlite3

import pytest

from commun.database.connexion import connecter
from commun.database.init_db import creer_base

TABLES_ATTENDUES = {
    "niveau", "specialite", "matiere", "salle", "type_seance", "responsable",
    "enseignant", "etudiant", "liste", "liste_etudiant", "seance", "rapport", "presence",

    # Application Enseignant
    "presence_detail", "presence_journal",

    # Application Administrateur
    "salle_type", "etudiant_compte", "etudiant_archive", "enseignant_archive",
    "administrateur", "agent", "point_controle", "badge", "journal_acces",
    "historique_correction", "historique_action",

    # Serveur local
    "seance_jour", "pointage", "notification", "pv_absence",
    # ajoutée par le Responsable (écran Paramètres)
    "parametre_seuil",
}


def compter(bd, table, where="1=1", *params):
    return bd.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", params).fetchone()[0]


def seance_sql(id_, jour="Mardi", debut="10:00", fin="11:30", salle=1):
    return ("INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,"
            "salle_id,type_id,liste_id) VALUES (?,?,?,?,1,1,?,1,1)", (id_, jour, debut, fin, salle))


# ---------- structure et réglages -----------------------------------------
def test_tables_exactes(bd):
    noms = {r[0] for r in bd.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    assert noms == TABLES_ATTENDUES


def test_reglages_connexion(bd):
    assert bd.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert bd.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
    assert bd.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"


def test_base_vide_saine(bd):
    assert bd.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert bd.execute("PRAGMA foreign_key_check").fetchall() == []


def test_creation_refuse_decraser(tmp_path):
    chemin = creer_base(tmp_path / "a.db")
    with pytest.raises(FileExistsError):
        creer_base(chemin)
    creer_base(chemin, force=True)  # --force autorisé


def test_connexion_base_absente(tmp_path):
    with pytest.raises(FileNotFoundError):
        connecter(tmp_path / "absente.db")


# ---------- données conservées fidèlement ---------------------------------
def test_matricule_garde_zeros_de_tete(jeu):
    assert jeu.execute("SELECT matricule FROM etudiant WHERE id=10").fetchone()[0] == "0011537211"


def test_grands_identifiants_etudiants(bd, jeu):
    bd.execute("INSERT INTO etudiant VALUES (37287505,'0001477051','M','A',2,1)")
    assert compter(bd, "etudiant", "id=37287505") == 1


# ---------- unicité ---------------------------------------------------------
@pytest.mark.parametrize("sql", [
    "INSERT INTO niveau(id,nom) VALUES (9,'L3')",
    "INSERT INTO specialite(id,nom) VALUES (9,'isi')",
    "INSERT INTO matiere(id,nom) VALUES (9,'Algo')",
    "INSERT INTO salle(id,nom) VALUES (9,'M1')",
    "INSERT INTO type_seance(id,valeur) VALUES (9,'TP')",
    "INSERT INTO etudiant VALUES (99,'0011537211','X','Y',2,1)",
    "INSERT INTO enseignant VALUES (9,'X','Y','a@x.dz','autre','h')",
    "INSERT INTO enseignant VALUES (9,'X','Y','autre@x.dz','a_1','h')",
    "INSERT INTO liste VALUES (9,'M1_ISI',2,1)",
    "INSERT INTO rapport(code,date_saisie,statut,matiere_id,liste_id) VALUES ('R1','2026-01-06 08:00:00','SAISI_SEMAINE',1,1)",
])
def test_unicite(jeu, sql):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(sql)


def test_responsable_username_unique(bd):
    bd.execute("INSERT INTO responsable(id,username,mot_de_passe) VALUES (1,'admin','h')")
    with pytest.raises(sqlite3.IntegrityError):
        bd.execute("INSERT INTO responsable(id,username,mot_de_passe) VALUES (2,'admin','h2')")


def test_champs_obligatoires(jeu):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute("INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES (50,'M',NULL,'P',2,1)")


# ---------- clés étrangères ----------------------------------------------
@pytest.mark.parametrize("sql", [
    "INSERT INTO etudiant VALUES (60,'Z1','N','P',99,1)",
    "INSERT INTO etudiant VALUES (60,'Z1','N','P',2,99)",
    "INSERT INTO liste VALUES (60,'L60',99,1)",
    "INSERT INTO liste_etudiant VALUES (1,999)",
    "INSERT INTO liste_etudiant VALUES (999,10)",
    "INSERT INTO presence VALUES (1,999,'present')",
    "INSERT INTO presence VALUES (999,10,'present')",
])
def test_cle_etrangere_inconnue(jeu, sql):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(sql)


@pytest.mark.parametrize("colonne", ["enseignant_id", "matiere_id", "salle_id", "type_id", "liste_id"])
def test_seance_reference_inconnue(jeu, colonne):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(f"UPDATE seance SET {colonne} = 999 WHERE id = 1")


# ---------- contrôles CHECK sur les séances --------------------------------
@pytest.mark.parametrize("jour", ["dimanche", "Vendredi", "Mon", ""])
def test_jour_invalide(jeu, jour):
    sql, p = seance_sql(5, jour=jour)
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(sql, p)


@pytest.mark.parametrize("jour", ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi"])
def test_jours_valides(jeu, jour):
    sql, p = seance_sql(5, jour=jour)
    jeu.execute(sql, p)


@pytest.mark.parametrize("debut,fin", [("8:00", "09:30"), ("08:00", "9:30"), ("0800", "0930"), ("08h00", "09h30"), ("08:60", "09:30")])
def test_format_heure_invalide(jeu, debut, fin):
    sql, p = seance_sql(5, debut=debut, fin=fin)
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(sql, p)


@pytest.mark.parametrize("debut,fin", [("10:00", "10:00"), ("11:00", "10:30")])
def test_debut_avant_fin(jeu, debut, fin):
    sql, p = seance_sql(5, debut=debut, fin=fin)
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(sql, p)


def test_seances_consecutives_meme_salle_autorisees(jeu):
    """Régression du bug Java : 08:00-09:30 puis 09:30-11:00 dans la même salle."""
    jeu.execute(*seance_sql(5, jour="Lundi", debut="09:30", fin="11:00"))
    jeu.execute(*seance_sql(6, jour="Lundi", debut="11:00", fin="12:30"))
    assert compter(jeu, "seance", "salle_id=1 AND jour='Lundi'") == 3


def test_ordre_des_heures_correct_une_fois_normalisees(jeu):
    jeu.execute(*seance_sql(5, jour="Lundi", debut="10:00", fin="11:00"))
    heures = [r[0] for r in jeu.execute("SELECT heure_debut FROM seance WHERE jour='Lundi' ORDER BY heure_debut")]
    assert heures == ["08:00", "10:00"]


# ---------- présences ------------------------------------------------------
@pytest.mark.parametrize("statut", ["Présent", "Absent", "Retard", "en retard", ""])
def test_statut_presence_invalide(jeu, statut):
    jeu.execute("INSERT INTO etudiant VALUES (12,'MAT12','N','P',2,1)")
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute("INSERT INTO presence VALUES (1,12,?)", (statut,))


def test_presence_unique_par_rapport_et_etudiant(jeu):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute("INSERT INTO presence VALUES (1,10,'absent')")


# ---------- suppressions : nettoyage des références -------------------------
def test_suppression_etudiant_nettoie_listes_et_presences(jeu):
    jeu.execute("DELETE FROM etudiant WHERE id=10")
    assert compter(jeu, "liste_etudiant", "etudiant_id=10") == 0
    assert compter(jeu, "presence", "etudiant_id=10") == 0
    assert compter(jeu, "liste_etudiant", "etudiant_id=11") == 1


def test_suppression_enseignant_supprime_ses_seances(jeu):
    jeu.execute("DELETE FROM enseignant WHERE id=1")
    assert compter(jeu, "seance") == 0
    assert jeu.execute("SELECT seance_id FROM rapport WHERE id=1").fetchone()[0] is None  # rapport conservé


def test_suppression_seance_conserve_rapport(jeu):
    jeu.execute("DELETE FROM seance WHERE id=1")
    assert compter(jeu, "rapport") == 1 and compter(jeu, "presence") == 2


def test_suppression_rapport_supprime_ses_presences(jeu):
    jeu.execute("DELETE FROM rapport WHERE id=1")
    assert compter(jeu, "presence") == 0


def test_suppression_liste_inutilisee_nettoie_ses_liens(jeu):
    jeu.execute("INSERT INTO liste VALUES (2,'Vide',2,1)")
    jeu.execute("INSERT INTO liste_etudiant VALUES (2,10)")
    jeu.execute("DELETE FROM liste WHERE id=2")
    assert compter(jeu, "liste_etudiant", "liste_id=2") == 0
    assert compter(jeu, "liste_etudiant", "liste_id=1") == 2


@pytest.mark.parametrize("table,id_", [
    ("niveau", 2), ("specialite", 1), ("matiere", 1), ("salle", 1), ("type_seance", 3), ("liste", 1),
])
def test_suppression_refusee_si_utilise(jeu, table, id_):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(f"DELETE FROM {table} WHERE id=?", (id_,))
    assert compter(jeu, table, "id=?", id_) == 1


def test_suppression_autorisee_si_non_utilise(jeu):
    jeu.execute("INSERT INTO salle(id,nom) VALUES (2,'Libre')")
    jeu.execute("DELETE FROM salle WHERE id=2")
    assert compter(jeu, "salle", "id=2") == 0


def test_integrite_apres_toutes_les_operations(jeu):
    jeu.execute("DELETE FROM etudiant WHERE id=10")
    jeu.execute("DELETE FROM enseignant WHERE id=1")
    assert jeu.execute("PRAGMA foreign_key_check").fetchall() == []
    assert jeu.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


# ---------- deux applications sur la même base ---------------------------------
def test_deux_connexions_simultanees(tmp_path):
    chemin = creer_base(tmp_path / "partage.db")
    responsable, enseignant = connecter(chemin), connecter(chemin)
    responsable.execute("INSERT INTO salle(id,nom) VALUES (1,'S1')")
    responsable.commit()
    assert enseignant.execute("SELECT nom FROM salle").fetchone()[0] == "S1"
    enseignant.execute("INSERT INTO matiere(id,nom) VALUES (1,'M')")
    enseignant.commit()
    assert responsable.execute("SELECT COUNT(*) FROM matiere").fetchone()[0] == 1
    responsable.close(); enseignant.close()


def test_lecture_pendant_ecriture_en_cours(tmp_path):
    chemin = creer_base(tmp_path / "partage.db")
    ecrivain, lecteur = connecter(chemin), connecter(chemin)
    ecrivain.execute("INSERT INTO salle(id,nom) VALUES (1,'S1')")   # transaction non validée
    assert lecteur.execute("SELECT COUNT(*) FROM salle").fetchone()[0] == 0  # WAL : le lecteur n'est pas bloqué
    ecrivain.commit()
    assert lecteur.execute("SELECT COUNT(*) FROM salle").fetchone()[0] == 1
    ecrivain.close(); lecteur.close()


def test_ecriture_concurrente_attend_puis_echoue_proprement(tmp_path):
    chemin = creer_base(tmp_path / "partage.db")
    a, b = connecter(chemin), connecter(chemin)
    b.execute("PRAGMA busy_timeout = 100")  # court pour le test
    a.execute("INSERT INTO salle(id,nom) VALUES (1,'S1')")
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        b.execute("INSERT INTO salle(id,nom) VALUES (2,'S2')")
    a.commit()
    b.execute("INSERT INTO salle(id,nom) VALUES (2,'S2')")
    b.commit()
    a.close(); b.close()
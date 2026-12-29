"""Tests du schéma SQLite : structure, contraintes, journaux immuables, concurrence."""
import re
import sqlite3
from pathlib import Path

import pytest

from commun.database.connexion import connecter
from commun.database.init_db import SCHEMA, creer_base

TABLES_ATTENDUES = {
    "personne", "utilisateur", "etudiant", "enseignant", "responsabledepartement", "administrateur", "agentservice", "badge",
    "niveau", "specialite", "matiere", "salle", "liste", "appartenance", "pointcontrole", "seance", "seanceliste", "presence",
    "correction", "tentativeacces", "procesverbal", "notification", "seuil", "historiqueaction",
}


def compter(bd, table, where="1=1", *params):
    return bd.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}", params).fetchone()[0]


# ---------- structure et réglages -----------------------------------------
def test_tables_exactes(bd):
    TABLES_ATTENDUES_PLANNING = {"planning", "seanceplanning"}     # semaine type du responsable
    noms = {r[0] for r in bd.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    assert noms == TABLES_ATTENDUES | TABLES_ATTENDUES_PLANNING
    assert [r[0] for r in bd.execute("SELECT name FROM sqlite_master WHERE type='view'")] == ["vueetudiant"]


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


def test_requetes_du_code_sans_ancienne_table():
    """Aucun dépôt ne lit encore une table de l'ancien schéma."""
    anciennes = r"\b(FROM|JOIN|INTO|UPDATE)\s+(liste_etudiant|rapport|type_seance|responsable|point_controle|journal_acces|historique_\w+|seance_jour|pointage|pv_absence|agent)\b"
    for fichier in (Path(SCHEMA).parents[1] / "repositories").glob("*.py"):
        assert not re.search(anciennes, fichier.read_text(encoding="utf-8")), fichier.name


# ---------- unicité, clés étrangères, contrôles -----------------------------------------------
@pytest.mark.parametrize("sql", [
    "INSERT INTO niveau VALUES (9,'L3')",
    "INSERT INTO specialite VALUES (9,'isi')",
    "INSERT INTO salle VALUES (9,'M1','TD')",
    "INSERT INTO personne VALUES (9,'X','Y','a@x.dz',NULL)",
    "UPDATE utilisateur SET login = 'a_1' WHERE idpersonne = 10",
    "UPDATE etudiant SET matricule = '0008737525' WHERE idpersonne = 10",
    "INSERT INTO presence(statut,idetudiant,idseance) VALUES ('ABSENT',10,1)",          # EF-13
])
def test_unicite(jeu, sql):
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        jeu.execute(sql)


@pytest.mark.parametrize("sql", [
    "INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (999,'z','h','ACTIF')",
    "INSERT INTO etudiant VALUES (999,'Z1')",
    "INSERT INTO liste VALUES (60,'L60',99,1)",
    "INSERT INTO appartenance VALUES (999,1)",
    "INSERT INTO seanceliste VALUES (1,999)",
    "UPDATE seance SET idenseignant = 10",                                                 # un étudiant n'est pas un enseignant
    "DELETE FROM niveau WHERE idniveau = 2",
    "DELETE FROM salle WHERE idsalle = 1",
    "DELETE FROM personne WHERE idpersonne = 10",
])
def test_cles_etrangeres(jeu, sql):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        jeu.execute(sql)


@pytest.mark.parametrize("sql", [
    "UPDATE salle SET type = 'Cuisine'",
    "UPDATE utilisateur SET statut = 'BLOQUE'",
    "UPDATE seance SET type = 'COUR'",
    "UPDATE seance SET etat = 'normale'",
    "UPDATE seance SET heurefin = heuredebut",
    "UPDATE presence SET statut = 'present'",
    "INSERT INTO tentativeacces(uid,dateheure,decision,idsalle,idpoint) VALUES ('A','x','REFUSE',1,1)",                    # refus sans motif
    "INSERT INTO tentativeacces(uid,dateheure,decision,motif,idsalle,idpoint) VALUES ('A','x','AUTORISE','CARTE_INVALIDE',1,1)",
])
def test_controles(jeu, sql):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        jeu.execute(sql)


def test_vue_etudiant(jeu):
    assert [tuple(r) for r in jeu.execute("SELECT * FROM vueetudiant ORDER BY idetudiant")] == [(10, "M1", "isi"), (11, "M1", "isi")]


# ---------- compléments : badge actif unique, journaux immuables (ES-07, RG-14) --------------------------------
def test_badges(jeu):
    ajouter = "INSERT INTO badge(uid, dateattribution, statut, idpersonne) VALUES (?, '2027-01-01', ?, ?)"
    jeu.execute(ajouter, ("AA11", "ACTIF", 10))
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(ajouter, ("AA11", "DESACTIVE", 11))            # un UID, une seule personne, même désactivé
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute(ajouter, ("BB22", "ACTIF", 10))                # une personne, un seul badge actif
    jeu.execute("UPDATE badge SET statut = 'DESACTIVE'")
    jeu.execute(ajouter, ("BB22", "ACTIF", 10))


LIGNES = {
    "tentativeacces": "INSERT INTO tentativeacces(uid,dateheure,decision,motif,idsalle,idpoint) VALUES ('AA','2027-01-05 08:00:00','REFUSE','CARTE_INVALIDE',1,1)",
    "correction": "INSERT INTO correction(dateheure,ancienstatut,nouveaustatut,motif,idpresence,idenseignant) VALUES ('x','ABSENT','PRESENT','Badge oublié',2,1)",
    "procesverbal": "INSERT INTO procesverbal(datecreation,idseance,idresponsable) VALUES ('x',1,1)",
    "historiqueaction": "INSERT INTO historiqueaction(dateheure,action,idutilisateur) VALUES ('x','création : salle',90)",
}


@pytest.mark.parametrize("table", LIGNES)
def test_journaux_ni_modifiables_ni_supprimables(jeu, table):
    jeu.execute("INSERT INTO pointcontrole VALUES (1,'PC',NULL,'ACTIF','x',1)")
    jeu.execute("INSERT INTO responsabledepartement VALUES (1)")
    jeu.execute(LIGNES[table])
    cle = jeu.execute(f"PRAGMA table_info({table})").fetchone()[1]
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être modifié"):
        jeu.execute(f"UPDATE {table} SET {cle} = 99")
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être supprimé"):
        jeu.execute(f"DELETE FROM {table}")
    assert compter(jeu, table) == 1


# ---------- deux applications sur la même base ---------------------------------
def test_deux_connexions_simultanees(tmp_path):
    chemin = creer_base(tmp_path / "partage.db")
    ecrivain, lecteur = connecter(chemin), connecter(chemin)
    ecrivain.execute("INSERT INTO matiere VALUES (1,'M')")            # transaction non validée
    assert compter(lecteur, "matiere") == 0                             # WAL : le lecteur n'est pas bloqué
    lecteur.execute("PRAGMA busy_timeout = 100")                       # court pour le test
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        lecteur.execute("INSERT INTO matiere VALUES (2,'N')")
    ecrivain.commit()
    lecteur.execute("INSERT INTO matiere VALUES (2,'N')")
    lecteur.commit()
    assert compter(ecrivain, "matiere") == 2
    ecrivain.close(), lecteur.close()

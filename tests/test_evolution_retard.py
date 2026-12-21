"""Évolution de la base : statut retard, détails de présence, journal, migration sans perte."""
import sqlite3

import pytest

from commun.database import evolution_retard
from commun.database.connexion import connecter
from commun.database.init_db import creer_base

ANCIEN_PRESENCE = """
CREATE TABLE presence (
    rapport_id   INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    statut       TEXT NOT NULL CHECK (statut IN ('present','absent')),
    PRIMARY KEY (rapport_id, etudiant_id)
) WITHOUT ROWID;
CREATE INDEX idx_presence_etudiant ON presence(etudiant_id);
"""


@pytest.fixture
def ancienne_base(tmp_path):
    """Base au schéma d'avant la migration, avec des présences."""
    chemin = creer_base(tmp_path / "ancienne.db")
    cx = sqlite3.connect(chemin)
    cx.executescript("DROP TABLE presence_journal; DROP TABLE presence_detail; DROP TABLE presence;" + ANCIEN_PRESENCE)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES (1,'A','B','a@x.dz','a_1','h');
        INSERT INTO etudiant VALUES (10,'0011537211','N1','P1',1,1),(11,'0008737525','N2','P2',1,1);
        INSERT INTO liste VALUES (1,'M1_ISI',1,1); INSERT INTO liste_etudiant VALUES (1,10),(1,11);
        INSERT INTO seance VALUES (1,'Lundi','08:00','09:30',1,1,1,1,1);
        INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id)
            VALUES (1,'R1','R','2026-01-05 08:00:00','SAISI_SEMAINE',1,1,1);
        INSERT INTO presence VALUES (1,10,'present'),(1,11,'absent');
    """)
    cx.commit()
    cx.close()
    return chemin


def test_nouvelle_base_a_le_schema_a_jour(tmp_path):
    chemin = creer_base(tmp_path / "neuve.db")
    assert evolution_retard.est_a_jour(chemin)


def test_migration_conserve_les_lignes_et_sauvegarde(ancienne_base):
    assert not evolution_retard.est_a_jour(ancienne_base)
    rapport = evolution_retard.migrer(ancienne_base)
    assert rapport["lignes"] == 2 and rapport["sauvegarde"].exists()
    cx = connecter(ancienne_base)
    assert [tuple(r) for r in cx.execute("SELECT * FROM presence ORDER BY etudiant_id")] == [
        (1, 10, "present"), (1, 11, "absent")]
    assert cx.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert cx.execute("PRAGMA foreign_key_check").fetchall() == []
    cx.close()
    assert evolution_retard.est_a_jour(ancienne_base)


def test_la_sauvegarde_garde_l_ancien_schema(ancienne_base):
    sauvegarde = evolution_retard.migrer(ancienne_base)["sauvegarde"]
    cx = sqlite3.connect(sauvegarde)
    assert cx.execute("SELECT COUNT(*) FROM presence").fetchone()[0] == 2
    assert "'retard'" not in cx.execute("SELECT sql FROM sqlite_master WHERE name='presence'").fetchone()[0]
    cx.close()


def test_migration_idempotente(ancienne_base):
    evolution_retard.migrer(ancienne_base)
    assert evolution_retard.migrer(ancienne_base)["deja_a_jour"] is True


def test_retard_et_insert_positionnel_a_3_valeurs(ancienne_base):
    evolution_retard.migrer(ancienne_base)
    cx = connecter(ancienne_base)
    cx.execute("INSERT INTO presence VALUES (1,10,'retard') ON CONFLICT(rapport_id, etudiant_id) DO UPDATE SET statut=excluded.statut")
    cx.execute("INSERT INTO presence_detail(rapport_id,etudiant_id,minutes_retard) VALUES (1,10,12)")
    assert cx.execute("SELECT source FROM presence_detail").fetchone()[0] == "badge"   # défaut : écrit par le badge
    with pytest.raises(sqlite3.IntegrityError):
        cx.execute("INSERT INTO presence VALUES (1,11,'en retard')")
    with pytest.raises(sqlite3.IntegrityError):
        cx.execute("UPDATE presence_detail SET minutes_retard = 0")
    cx.close()


def test_detail_supprime_avec_la_presence_et_journal_avec_le_rapport(ancienne_base):
    evolution_retard.migrer(ancienne_base)
    cx = connecter(ancienne_base)
    cx.execute("INSERT INTO presence_detail(rapport_id,etudiant_id,minutes_retard,source) VALUES (1,10,5,'manuel')")
    cx.execute("INSERT INTO presence_journal(rapport_id,etudiant_id,enseignant_id,ancien_statut,nouveau_statut,"
               "nouveau_minutes,date_modification) VALUES (1,10,1,'present','retard',5,'2026-01-05 09:00:00')")
    cx.execute("DELETE FROM presence WHERE etudiant_id = 10")
    assert cx.execute("SELECT COUNT(*) FROM presence_detail").fetchone()[0] == 0
    cx.execute("DELETE FROM rapport WHERE id = 1")
    assert cx.execute("SELECT COUNT(*) FROM presence_journal").fetchone()[0] == 0
    cx.close()


def test_base_absente(tmp_path):
    with pytest.raises(FileNotFoundError):
        evolution_retard.migrer(tmp_path / "absente.db")
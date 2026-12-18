"""Schéma Administration : mise à jour d'une base existante, contraintes des badges, journaux immuables."""
import shutil
import sqlite3
from pathlib import Path

import pytest

from commun.database.connexion import CHEMIN_PAR_DEFAUT, connecter
from commun.database.init_db import creer_base
from commun.database.mise_a_jour import mettre_a_jour

ANCIEN_SCHEMA = Path(__file__).with_name("donnees") / "schema_avant_admin.sql"


def structure(cx):
    """Tables (colonnes), index et triggers : de quoi comparer deux bases sans dépendre du texte SQL."""
    objets = cx.execute("SELECT type, name, tbl_name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name").fetchall()
    colonnes = {t: sorted((r[1], r[2].upper(), r[3], r[5]) for r in cx.execute(f"PRAGMA table_info({t})"))
                for (ty, t, _) in objets if ty == "table"}
    return [tuple(o) for o in objets], colonnes


def base_ancienne(tmp_path):
    chemin = tmp_path / "ancienne.db"
    cx = sqlite3.connect(chemin)
    cx.executescript(ANCIEN_SCHEMA.read_text(encoding="utf-8"))
    cx.executescript("""INSERT INTO niveau VALUES (1,'M1'); INSERT INTO specialite VALUES (1,'isi');
        INSERT INTO salle(id,nom) VALUES (1,'A1');
        INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES (10,'001','N','P',1,1);""")
    cx.commit()
    cx.close()
    return chemin


def test_mise_a_jour_donne_la_meme_structure_qu_une_base_neuve(tmp_path):
    ancienne = connecter(base_ancienne(tmp_path))
    crees = mettre_a_jour(ancienne)
    assert {"salle_type", "badge", "journal_acces", "etudiant_actif"} <= set(crees)
    neuve = connecter(creer_base(tmp_path / "neuve.db"))
    assert structure(ancienne) == structure(neuve)


def test_mise_a_jour_idempotente_et_sans_perte(tmp_path):
    cx = connecter(base_ancienne(tmp_path))
    mettre_a_jour(cx)
    avant = structure(cx)
    assert mettre_a_jour(cx) == []
    assert structure(cx) == avant
    assert [tuple(r) for r in cx.execute("SELECT matricule FROM etudiant_actif")] == [("001",)]
    assert [tuple(r) for r in cx.execute("SELECT * FROM salle")] == [(1, "A1")]


def test_mise_a_jour_sur_base_neuve_ne_change_rien(bd):
    avant = structure(bd)
    assert mettre_a_jour(bd) == []
    assert structure(bd) == avant


@pytest.mark.skipif(not CHEMIN_PAR_DEFAUT.exists(), reason="data/presences.db absente")
def test_mise_a_jour_de_la_base_reelle_sur_une_copie(tmp_path):
    copie = tmp_path / "copie.db"
    src, dst = sqlite3.connect(CHEMIN_PAR_DEFAUT), sqlite3.connect(copie)
    src.backup(dst)
    src.close(), dst.close()
    cx = connecter(copie)
    tables = [r[0] for r in cx.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN "
                                       "('etudiant','enseignant','presence','seance','rapport','salle')")]
    avant = {t: cx.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
    mettre_a_jour(cx)
    mettre_a_jour(cx)
    assert {t: cx.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables} == avant
    assert cx.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert cx.execute("PRAGMA foreign_key_check").fetchall() == []


# ---------- badges (RG-01) ------------------------------------------------------------
def badge(bd, uid, *, etudiant=None, enseignant=None, agent=None, actif=1):
    bd.execute("INSERT INTO badge(uid, etudiant_id, enseignant_id, agent_id, actif, associe_le) VALUES (?,?,?,?,?, '2026-01-01 08:00:00')",
               (uid, etudiant, enseignant, agent, actif))


def test_un_uid_actif_une_seule_personne(jeu):
    badge(jeu, "AA11", etudiant=10)
    with pytest.raises(sqlite3.IntegrityError):
        badge(jeu, "AA11", etudiant=11)
    badge(jeu, "AA11", etudiant=11, actif=0)          # un ancien badge inactif peut porter le même UID


def test_une_personne_un_seul_badge_actif(jeu):
    badge(jeu, "AA11", etudiant=10)
    with pytest.raises(sqlite3.IntegrityError):
        badge(jeu, "BB22", etudiant=10)
    jeu.execute("UPDATE badge SET actif=0 WHERE uid='AA11'")
    badge(jeu, "BB22", etudiant=10)


@pytest.mark.parametrize("porteurs", [{}, {"etudiant": 10, "enseignant": 1}])
def test_badge_exactement_un_porteur(jeu, porteurs):
    with pytest.raises(sqlite3.IntegrityError):
        badge(jeu, "CC33", **porteurs)


# ---------- ES-07 / RG-14 : journal et historiques immuables -----------------------------------
LIGNES = {
    "journal_acces": "INSERT INTO journal_acces(horodatage,uid,salle_id,salle,decision,motif) VALUES ('2026-01-05 08:00:00','AA',1,'M1','refuse','Carte invalide')",
    "historique_correction": "INSERT INTO historique_correction(horodatage,auteur,ancien_statut,nouveau_statut,motif) VALUES ('2026-01-05 09:00:00','B A','absent','present','Badge oublié')",
    "historique_action": "INSERT INTO historique_action(horodatage,role,acteur,action,objet) VALUES ('2026-01-05 09:00:00','administrateur','admin','création','salle')",
}


@pytest.mark.parametrize("table", LIGNES)
def test_journaux_ni_modifiables_ni_supprimables(jeu, table):
    jeu.execute(LIGNES[table])
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être modifié"):
        jeu.execute(f"UPDATE {table} SET horodatage = '2000-01-01 00:00:00'")
    with pytest.raises(sqlite3.IntegrityError, match="ne peut pas être supprimé"):
        jeu.execute(f"DELETE FROM {table}")
    assert jeu.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 1


def test_motif_de_correction_obligatoire(jeu):
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute("INSERT INTO historique_correction(horodatage,auteur,ancien_statut,nouveau_statut,motif) VALUES ('x','a','absent','present','  ')")


def test_supprimer_une_salle_garde_son_journal(jeu):
    jeu.execute("INSERT INTO salle(id,nom) VALUES (2,'Libre')")
    jeu.execute("INSERT INTO point_controle(identifiant, salle_id, cle_hash) VALUES ('PC-1', 2, 'h')")
    jeu.execute(LIGNES["journal_acces"].replace("1,'M1'", "2,'Libre'"))
    jeu.execute("DELETE FROM salle WHERE id=2")
    assert jeu.execute("SELECT salle FROM journal_acces").fetchone()[0] == "Libre"
    assert jeu.execute("SELECT salle_id FROM point_controle").fetchone()[0] is None     # le point est libéré


def test_type_de_salle_controle(jeu):
    jeu.execute("INSERT INTO salle_type VALUES (1, 'Amphithéâtre')")
    with pytest.raises(sqlite3.IntegrityError):
        jeu.execute("UPDATE salle_type SET type = 'Cuisine'")


def test_vues_des_comptes_actifs(jeu):
    jeu.execute("INSERT INTO etudiant_archive VALUES (10, '2026-01-01 00:00:00')")
    assert [r[0] for r in jeu.execute("SELECT id FROM etudiant_actif")] == [11]
    assert jeu.execute("SELECT COUNT(*) FROM presence WHERE etudiant_id = 10").fetchone()[0] == 1   # historique conservé

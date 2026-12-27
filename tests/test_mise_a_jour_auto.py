"""Lancement du Responsable sur une base ancienne : tables manquantes ajoutées, sauvegarde, rien d'existant modifié."""
import sqlite3

import pytest

from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.database.mise_a_jour import a_jour, assurer_a_jour, tables_administration


def test_base_ancienne_recoit_les_tables_manquantes_avec_sauvegarde(tmp_path):
    chemin = creer_base(tmp_path / "presences.db")
    cx = sqlite3.connect(chemin)
    cx.execute("INSERT INTO responsable(username, mot_de_passe) VALUES ('admin', 'h')")
    cx.execute("DROP TABLE parametre_seuil")                 # base créée avant l'ajout de la table
    cx.commit()
    cx.close()

    sauvegarde = assurer_a_jour(chemin)
    assert sauvegarde is not None and sauvegarde.exists()
    # la sauvegarde est celle d'avant : la table manquait encore
    assert sqlite3.connect(sauvegarde).execute(
        "SELECT name FROM sqlite_master WHERE name = 'parametre_seuil'").fetchall() == []
    cx = connecter(chemin)
    try:
        assert a_jour(cx)
        assert cx.execute("SELECT COUNT(*) FROM parametre_seuil").fetchone()[0] == 1
        assert cx.execute("SELECT username FROM responsable").fetchone()[0] == "admin"     # donnée d'origine conservée
    finally:
        cx.close()


def test_base_a_jour_n_est_pas_touchee(tmp_path):
    chemin = creer_base(tmp_path / "presences.db")
    avant = {p.name for p in tmp_path.iterdir()}
    assert assurer_a_jour(chemin) is None
    assert {p.name for p in tmp_path.iterdir()} == avant


def test_base_absente_est_signalee(tmp_path):
    with pytest.raises(FileNotFoundError, match="init_db"):
        assurer_a_jour(tmp_path / "absente.db")


def test_toutes_les_tables_d_administration_sont_reconnues():
    attendues = {"parametre_seuil", "notification", "pv_absence", "historique_action", "historique_correction", "etudiant_actif"}
    assert attendues <= tables_administration()

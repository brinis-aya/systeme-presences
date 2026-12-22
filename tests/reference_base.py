"""Base temporaire pour les tests des vues emploi du temps et étudiants."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from commun.database.connexion import VARIABLE_ENV

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = tmp_path / "vues_reference.db"
    with closing(sqlite3.connect(chemin)) as cx:
        cx.executescript((RACINE / "commun/database/schema-reference.sql").read_text(encoding="utf-8"))
        cx.executescript("""
            PRAGMA foreign_keys = ON;
            INSERT INTO personne (idpersonne, nom, prenom) VALUES
              (1,'A','B'),(2,'C','D'),(10,'ZIANI','Sara'),(11,'AMRANI','Omar'),
              (12,'BENALI','Lina'),(13,'HADJ','Yacine');
            INSERT INTO utilisateur (idpersonne, login, motdepassehash, statut) VALUES
              (1,'fixture_1','NON_CONFIGURE','ACTIF'),(2,'fixture_2','NON_CONFIGURE','ACTIF'),
              (10,'fixture_10','NON_CONFIGURE','ACTIF'),(11,'fixture_11','NON_CONFIGURE','ACTIF'),
              (12,'fixture_12','NON_CONFIGURE','ACTIF'),(13,'fixture_13','NON_CONFIGURE','ACTIF');
            INSERT INTO enseignant (idpersonne) VALUES (1),(2);
            INSERT INTO etudiant (idpersonne, matricule) VALUES
              (10,'0011'),(11,'0012'),(12,'0013'),(13,'0014');
            INSERT INTO niveau VALUES (1,'M1'),(2,'L3');
            INSERT INTO specialite VALUES (1,'ISI'),(2,'Reseaux');
            INSERT INTO matiere VALUES (1,'Algo'),(2,'Reseaux');
            INSERT INTO salle VALUES (1,'B2','TD');
            INSERT INTO liste VALUES
              (1,'M1 ISI G1',1,1),(2,'L3 Reseaux G1',2,2),(3,'Autre',1,2);
            INSERT INTO appartenance VALUES (10,1),(11,1),(12,2),(13,3);
            INSERT INTO seance (idseance, date, heuredebut, heurefin, type,
                                idenseignant, idmatiere, idsalle) VALUES
              (1,'2026-12-21','08:00:00','09:30:00','COURS',1,1,1),
              (2,'2026-12-22','10:00:00','11:30:00','TD',1,2,1),
              (3,'2026-12-22','13:00:00','14:30:00','TP',1,1,1),
              (4,'2026-12-24','08:00:00','09:30:00','COURS',2,1,1);
            INSERT INTO seanceliste VALUES (1,1),(2,2),(3,1),(4,3);
        """)
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    return chemin

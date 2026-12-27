"""Base de test de l'application Responsable : fichier SQLite neuf, jeu fictif, PRESENCES_DB pointée dessus."""
import sqlite3

import pytest

from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.models.compte import CompteResponsable
from commun.utils.securite import hacher_mot_de_passe

ACTEUR = CompteResponsable(id=1, username="resp", nom="Benali", prenom="Samia", email="resp@univ.dz")
MOT_DE_PASSE = "motdepasse1"

JEU = """
INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1');
INSERT INTO specialite(id,nom) VALUES (1,'ISI'),(2,'Réseaux');
INSERT INTO matiere(id,nom) VALUES (1,'Algo'),(2,'Bases de données');
INSERT INTO salle(id,nom) VALUES (1,'M1'),(2,'M2');
INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
  (1,'Ali','Bouzid','ali@univ.dz','a_1','h'),(2,'Cherif','Dalia','dalia@univ.dz','d_2','h');
INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES
  (10,'0011537211','Amrani','Yasmine',2,1),(11,'0008737525','Saidi','Karim',2,1),(12,'0009999999','Hamdi','Lina',2,1);
INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1_ISI',2,1);
INSERT INTO liste_etudiant VALUES (1,10),(1,11);
INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
  VALUES (1,'Lundi','08:00','09:30',1,1,1,3,1);
INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id)
  VALUES (1,'R1','Rapport 1','2026-01-05 08:00:00','SAISI_SEMAINE',1,1,1);
INSERT INTO presence VALUES (1,10,'present'),(1,11,'absent');
INSERT INTO responsable(id,username,mot_de_passe,nom,prenom,email)
  VALUES (1,'resp','__HASH__','Benali','Samia','resp@univ.dz');
"""


@pytest.fixture
def base(tmp_path, monkeypatch):
    """Base neuve avec le jeu fictif ; les services et dépôts par défaut l'utilisent via PRESENCES_DB."""
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript(JEU.replace("__HASH__", hacher_mot_de_passe(MOT_DE_PASSE, iterations=1000)))
    cx.commit()
    cx.close()
    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    return chemin


def lire(chemin, sql, params=()):
    cx = sqlite3.connect(chemin)
    try:
        return cx.execute(sql, params).fetchall()
    finally:
        cx.close()


def inserer(chemin, sql, params=()):
    cx = sqlite3.connect(chemin)
    try:
        with cx:
            cx.execute(sql, params)
    finally:
        cx.close()

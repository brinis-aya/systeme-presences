import pytest

from commun.database.connexion import connecter
from commun.database.init_db import creer_base


@pytest.fixture
def bd(tmp_path):
    """Base vide neuve, créée depuis schema.sql, avec les réglages de production."""
    chemin = creer_base(tmp_path / "test.db")
    connexion = connecter(chemin)
    yield connexion
    connexion.close()


@pytest.fixture
def jeu(bd):
    """Jeu minimal de données de test (fictif, uniquement pour les tests)."""
    bd.executescript("""
        INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite(id,nom) VALUES (1,'isi'),(2,'reseau');
        INSERT INTO matiere(id,nom) VALUES (1,'Algo');
        INSERT INTO salle(id,nom) VALUES (1,'M1');
        INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe)
            VALUES (1,'A','B','a@x.dz','a_1','h');
        INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id)
            VALUES (10,'0011537211','N1','P1',2,1),(11,'0008737525','N2','P2',2,1);
        INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1_ISI',2,1);
        INSERT INTO liste_etudiant VALUES (1,10),(1,11);
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
            VALUES (1,'Lundi','08:00','09:30',1,1,1,3,1);
        INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id)
            VALUES (1,'R1','Rapport 1','2026-01-05 08:00:00','SAISI_SEMAINE',1,1,1);
        INSERT INTO presence VALUES (1,10,'present'),(1,11,'absent');
    """)
    bd.commit()
    return bd

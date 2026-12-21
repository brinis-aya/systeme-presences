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
    """Jeu minimal de données de test (fictif, uniquement pour les tests). 1 : enseignant ; 10, 11 : étudiants ; 90 : ADMIN."""
    bd.executescript("""
        INSERT INTO niveau VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite VALUES (1,'isi'),(2,'reseau');
        INSERT INTO matiere VALUES (1,'Algo');
        INSERT INTO salle VALUES (1,'M1','TD');
        INSERT INTO personne(idpersonne,nom,prenom,email) VALUES
            (1,'A','B','a@x.dz'),(10,'N1','P1','p1@x.dz'),(11,'N2','P2','p2@x.dz'),(90,'admin','','admin@x.dz');
        INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES
            (1,'a_1','h','ACTIF'),(10,'0011537211','h','ACTIF'),(11,'0008737525','h','ACTIF'),(90,'admin','h','ACTIF');
        INSERT INTO enseignant VALUES (1,NULL);
        INSERT INTO etudiant VALUES (10,'0011537211'),(11,'0008737525');
        INSERT INTO administrateur VALUES (90);
        INSERT INTO liste VALUES (1,'M1_ISI',2,1);
        INSERT INTO appartenance VALUES (10,1),(11,1);
        INSERT INTO seance(idseance,date,heuredebut,heurefin,type,idenseignant,idsalle,idmatiere)
            VALUES (1,'2027-01-04','08:00:00','09:30:00','COURS',1,1,1);
        INSERT INTO seanceliste VALUES (1,1);
        INSERT INTO presence(idpresence,statut,idetudiant,idseance) VALUES (1,'PRESENT',10,1),(2,'ABSENT',11,1);
    """)
    bd.commit()
    return bd

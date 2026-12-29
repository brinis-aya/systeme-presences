"""Enseignant : un seul créneau par semaine à l'écran, et étudiants visibles avant la première date."""
from datetime import date, timedelta

from app_enseignant.repositories.emploi_du_temps_repository import EmploiDuTempsRepository
from commun.database.connexion import connecter
from commun.database.init_db import creer_base


def test_un_creneau_par_semaine(tmp_path):
    chemin = creer_base(tmp_path / "presences.db")
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO personne(idpersonne,nom,prenom) VALUES (2,'B','K');
        INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut) VALUES (2,'k','x','ACTIF');
        INSERT INTO enseignant(idpersonne) VALUES (2);
        INSERT INTO matiere VALUES (1,'Algo'); INSERT INTO salle VALUES (1,'M2','TP');
    """)
    aujourdhui = date.today()
    ids = []
    for decalage in (-7, 0, 7):
        ids.append(cx.execute(
            "INSERT INTO seance(date,heuredebut,heurefin,type,idenseignant,idsalle,idmatiere) "
            "VALUES (?, '08:00:00', '09:30:00', 'TP', 2, 1, 1)",
            ((aujourdhui + timedelta(days=decalage)).isoformat(),)).lastrowid)
    cx.commit()
    cx.close()
    seances = EmploiDuTempsRepository(lambda: connecter(chemin)).obtenir_seances(2)
    assert [s["id"] for s in seances] == [ids[1]]

"""EF-15 : sorties des séances 4 et 5 (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
for seance in (4, 5):
    print("Séance", seance)
    for ligne in cx.execute("""SELECT pe.prenom, substr(p.heureentree, 12, 5), substr(p.heuresortie, 12, 5), p.dureeeffective, p.statut
                               FROM presence p JOIN personne pe ON pe.idpersonne = p.idetudiant
                               WHERE p.idseance = ? ORDER BY pe.prenom""", (seance,)):
        print("   prénom, entrée, sortie, durée, statut :", ligne)
cx.close()

"""EF-17 : PV, notification et absences de la séance 3 (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
q = lambda sql: cx.execute(sql).fetchall()

print("PV            :", q("SELECT datecreation, type FROM procesverbal WHERE idseance = 3"))
print("Notifications :", q("SELECT dateenvoi, type FROM notification WHERE idseance = 3"))
print("Présences     :", q("""SELECT pe.prenom, p.statut FROM presence p JOIN personne pe ON pe.idpersonne = p.idetudiant
                             WHERE p.idseance = 3 ORDER BY pe.prenom"""))
cx.close()

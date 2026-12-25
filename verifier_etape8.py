"""Vérification du scénario « Absences en fin de séance » (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
for ligne in cx.execute("""SELECT pe.prenom, substr(p.heureentree, 12, 5), p.statut
                           FROM presence p JOIN personne pe ON pe.idpersonne = p.idetudiant
                           WHERE p.idseance = 43 ORDER BY pe.prenom DESC"""):
    print("Présence :", ligne)
print("PV       :", cx.execute("SELECT COUNT(*) FROM procesverbal WHERE idseance = 43").fetchone()[0])
cx.close()

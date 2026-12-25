"""Vérification du scénario « Retards automatiques » (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
for ligne in cx.execute("""SELECT pe.prenom, substr(p.heureentree, 12, 5), p.statut
                           FROM presence p JOIN personne pe ON pe.idpersonne = p.idetudiant
                           WHERE p.idseance = 42 ORDER BY p.heureentree"""):
    print("Présence :", ligne)
print("PV       :", cx.execute("SELECT COUNT(*) FROM procesverbal WHERE idseance = 42").fetchone()[0])
cx.close()

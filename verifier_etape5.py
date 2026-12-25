"""Vérification du scénario « Salle sans étudiant » (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
q = lambda sql: cx.execute(sql).fetchall()

print("Séance        :", q("SELECT date, heuredebut, etat, heurearriveeenseignant FROM seance WHERE idseance = 41"))
print("PV            :", q("SELECT type, datecreation, description FROM procesverbal WHERE idseance = 41"))
print("Notifications :", q("SELECT type, statut, idresponsable, dateenvoi FROM notification WHERE idseance = 41"))
print("Présences     :", q("SELECT COUNT(*) FROM presence WHERE idseance = 41")[0][0])
cx.close()

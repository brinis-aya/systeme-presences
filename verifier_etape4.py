"""Vérification du scénario « Enseignant absent » (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
q = lambda sql: cx.execute(sql).fetchall()

print("Séance        :", q("SELECT date, heuredebut, etat, heurearriveeenseignant FROM seance WHERE idseance = 40"))
print("Notifications :", q("SELECT type, statut, idresponsable, dateenvoi FROM notification WHERE idseance = 40"))
print("Présences     :", q("SELECT COUNT(*) FROM presence WHERE idseance = 40")[0][0])
print("PV            :", q("SELECT COUNT(*) FROM procesverbal WHERE idseance = 40")[0][0])
cx.close()

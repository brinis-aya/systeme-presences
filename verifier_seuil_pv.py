"""Seuil de la salle vide : PV, notifications et doublons (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
q = lambda sql, s: cx.execute(sql, (s,)).fetchall()

for seance in (44, 45):
    s = q("SELECT date, heurearriveeenseignant FROM seance WHERE idseance = ?", seance)
    if not s:
        print("Séance", seance, ": absente (exécuter test_seuil_pv.sql)")
        continue
    pv = q("SELECT datecreation FROM procesverbal WHERE idseance = ?", seance)
    notes = q("SELECT dateenvoi FROM notification WHERE idseance = ? AND type = 'ABSENCE_COLLECTIVE'", seance)
    print(f"Séance {seance} du {s[0][0]} | arrivée {s[0][1]}")
    print(f"   PV : {len(pv)} {[p[0] for p in pv]}")
    print(f"   Notifications : {len(notes)} {[n[0] for n in notes]}")
cx.close()

"""EF-16 / EF-03 : séance du 31/12 (lecture seule)."""
import os
import sqlite3

cx = sqlite3.connect(os.environ["PRESENCES_DB"])
for titre, requete in (
        ("Séance (état, arrivée)", "SELECT etat, heurearriveeenseignant FROM seance WHERE idseance = 6"),
        ("Présences créées", "SELECT COUNT(*) FROM presence WHERE idseance = 6"),
        ("Procès-verbaux", "SELECT COUNT(*) FROM procesverbal WHERE idseance = 6"),
        ("Journal (heure, UID, décision, motif)", """SELECT substr(dateheure, 12, 5), uid, decision, motif FROM tentativeacces
                                                    WHERE substr(dateheure, 1, 10) = '2026-12-31' ORDER BY idacces""")):
    print(titre, cx.execute(requete).fetchall())
cx.close()

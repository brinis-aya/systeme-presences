-- Seuil de 15 min (EF-17) : à exécuter UNE seule fois sur essai.db
-- Dates futures : l'heure réelle ne déclenche aucune échéance sur ces séances.
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere) VALUES
  (44, date('now','localtime','+1 day'),  '11:00:00', '12:00:00', 'TD', 1, 1, 1),
  (45, date('now','localtime','+2 days'), '11:00:00', '12:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (44, 1), (45, 1);
COMMIT;
SELECT 1;

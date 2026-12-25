-- Étape 5 (EF-17) : à exécuter UNE seule fois sur essai.db
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (41, date('now','localtime'), '11:00:00', '12:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (41, 1);
COMMIT;

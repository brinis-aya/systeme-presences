-- Étape 8 (EF-12) : à exécuter UNE seule fois sur essai.db (après l'étape 6)
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (43, date('now','localtime'), '18:00:00', '19:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (43, 2);
COMMIT;

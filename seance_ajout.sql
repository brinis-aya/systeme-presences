-- Nouvelle séance : lundi 28/12/2026, 13:00 - 14:00 (à exécuter UNE seule fois)
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (46, '2026-12-28', '13:00:00', '14:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (46, 1);
COMMIT;

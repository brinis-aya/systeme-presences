-- EF-16 / EF-03 : une séance neuve le 31/12 sur essai_v2.db, une seule fois
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere) VALUES
  (6, '2026-12-31', '09:00:00', '10:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (6, 1);
COMMIT;

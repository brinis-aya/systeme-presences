-- EF-15 : deux séances du 30/12 sur essai_v2.db, une seule fois
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere) VALUES
  (4, '2026-12-30', '09:00:00', '10:00:00', 'TD', 1, 1, 1),   -- sortie non badgée
  (5, '2026-12-30', '14:00:00', '15:00:00', 'TD', 1, 1, 1);   -- sortie badgée
INSERT INTO seanceliste(idseance, idliste) VALUES (4, 1), (5, 1);
COMMIT;

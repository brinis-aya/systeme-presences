-- Enseignant arrivé en retard (EF-04) : sur essai_v2.db, une seule fois
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (2, '2026-12-28', '09:00:00', '10:30:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (2, 1);
COMMIT;

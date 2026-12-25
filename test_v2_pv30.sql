-- EF-17 à 30 minutes : sur essai_v2.db, une seule fois
PRAGMA foreign_keys = ON;
BEGIN;
-- responsable de test, nécessaire pour enregistrer la notification
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (100, 'Responsable', 'Test', 'resp@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut)
  SELECT 100, 'resp_test', motdepassehash, 'ACTIF' FROM utilisateur WHERE login = 'nadia';
INSERT INTO responsabledepartement(idpersonne) VALUES (100);
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (3, '2026-12-29', '11:00:00', '12:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (3, 1);
COMMIT;

-- Étape 4 (EF-16) : à exécuter UNE seule fois sur essai.db
PRAGMA foreign_keys = ON;
BEGIN;
-- Un responsable actif est nécessaire pour enregistrer la notification
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (100, 'Responsable', 'Test', 'resp@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut)
  SELECT 100, 'resp_test', motdepassehash, 'ACTIF' FROM utilisateur WHERE login = 'nadia';
INSERT INTO responsabledepartement(idpersonne) VALUES (100);
-- Séance de test aujourd'hui, 08:00 - 08:55
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (40, date('now','localtime'), '08:00:00', '08:55:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (40, 1);
COMMIT;

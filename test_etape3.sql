-- Étape 3 : à exécuter UNE fois sur la base essai.db existante
-- Connexion Admin : login admin / mot de passe test1234
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (3, 'Admin', 'Test', 'admin@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut) VALUES (3, 'admin', 'pbkdf2_sha256$600000$a4e157dbc819b5004a01588a41c94f17$cf62ec59690b997cef0f8242a9432cb57db15b11b60df57c30b826b20fe1a0a8', 'ACTIF');
INSERT INTO administrateur(idpersonne) VALUES (3);

-- Nouvelle séance aujourd'hui, 14:00 - 15:30 (pour tester le nouveau badge)
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (2, date('now','localtime'), '14:00:00', '15:30:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (2, 1);
COMMIT;

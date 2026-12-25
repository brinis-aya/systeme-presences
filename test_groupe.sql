-- Deuxième étudiant du Groupe 1 + séance du dimanche 27/12 (à exécuter UNE seule fois)
-- Le badge n'est pas créé ici : il est associé dans l'application Admin.
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (103, 'Groupe', 'Lina', 'lina@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut)
  SELECT 103, 'lina_test', motdepassehash, 'ACTIF' FROM utilisateur WHERE login = 'nadia';
INSERT INTO etudiant(idpersonne, matricule) VALUES (103, 'TEST103');
INSERT INTO appartenance(idetudiant, idliste) VALUES (103, 1);
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (47, '2026-12-27', '09:00:00', '10:00:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (47, 1);
COMMIT;

-- Nouvelle version, étape 1 (EF-04) : après test_liaison.sql, sur essai_v2.db, une seule fois
PRAGMA foreign_keys = ON;
BEGIN;
UPDATE seance SET date = '2026-12-27' WHERE idseance = 1;          -- 09:00 - 10:30
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES (103, 'Groupe', 'Lina', 'lina@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut)
  SELECT 103, 'lina_test', motdepassehash, 'ACTIF' FROM utilisateur WHERE login = 'nadia';
INSERT INTO etudiant(idpersonne, matricule) VALUES (103, 'TEST103');
INSERT INTO appartenance(idetudiant, idliste) VALUES (103, 1);
INSERT INTO badge(uid, dateattribution, statut, idpersonne) VALUES ('FFFF0103', '2026-12-23', 'ACTIF', 103);
COMMIT;

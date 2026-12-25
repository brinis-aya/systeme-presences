-- Étape 6 (retards automatiques) : à exécuter UNE seule fois sur essai.db
PRAGMA foreign_keys = ON;
BEGIN;
INSERT INTO personne(idpersonne, nom, prenom, email) VALUES
  (101, 'Limite', 'Sara', 'sara@test.dz'), (102, 'Retard', 'Karim', 'karim@test.dz');
INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut)
  SELECT p.idpersonne, lower(p.prenom) || '_test', u.motdepassehash, 'ACTIF'
  FROM personne p, utilisateur u WHERE p.idpersonne IN (101, 102) AND u.login = 'nadia';
INSERT INTO etudiant(idpersonne, matricule) VALUES (101, 'TEST101'), (102, 'TEST102');
INSERT INTO badge(uid, dateattribution, statut, idpersonne) VALUES
  ('DDDD0101', date('now','localtime'), 'ACTIF', 101),
  ('EEEE0102', date('now','localtime'), 'ACTIF', 102);
-- Groupe séparé pour ne pas modifier les listes déjà testées
INSERT INTO liste(idliste, nom, idniveau, idspecialite) VALUES (2, 'Groupe 2', 1, 1);
INSERT INTO appartenance(idetudiant, idliste) VALUES (101, 2), (102, 2);
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (42, date('now','localtime'), '16:00:00', '17:30:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (42, 2);
COMMIT;

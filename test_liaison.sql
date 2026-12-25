-- Données de test Enseignant <-> Simulateur (à exécuter sur une base NEUVE)
-- Connexion enseignant : login nadia / mot de passe test1234
PRAGMA foreign_keys = ON;
BEGIN;

INSERT INTO personne(idpersonne, nom, prenom, email) VALUES
  (1, 'Benali', 'Nadia', 'nadia@test.dz'),
  (2, 'Test',   'Amine', 'amine@test.dz');

INSERT INTO utilisateur(idpersonne, login, motdepassehash, statut) VALUES
  (1, 'nadia', 'pbkdf2_sha256$600000$a4e157dbc819b5004a01588a41c94f17$cf62ec59690b997cef0f8242a9432cb57db15b11b60df57c30b826b20fe1a0a8', 'ACTIF'),
  (2, 'amine', 'pbkdf2_sha256$600000$a4e157dbc819b5004a01588a41c94f17$cf62ec59690b997cef0f8242a9432cb57db15b11b60df57c30b826b20fe1a0a8', 'ACTIF');

INSERT INTO enseignant(idpersonne, grade) VALUES (1, 'MCB');
INSERT INTO etudiant(idpersonne, matricule)  VALUES (2, 'TEST001');

INSERT INTO badge(idbadge, uid, dateattribution, statut, idpersonne) VALUES
  (1, 'AAAA0001', date('now','localtime'), 'ACTIF', 1),
  (2, 'BBBB0002', date('now','localtime'), 'ACTIF', 2);

INSERT INTO niveau(idniveau, libelle)         VALUES (1, 'M2');
INSERT INTO specialite(idspecialite, libelle) VALUES (1, 'ISI');
INSERT INTO liste(idliste, nom, idniveau, idspecialite) VALUES (1, 'Groupe 1', 1, 1);
INSERT INTO appartenance(idetudiant, idliste) VALUES (2, 1);

INSERT INTO matiere(idmatiere, nom)  VALUES (1, 'IDM');
INSERT INTO salle(idsalle, nom, type) VALUES (1, 'TD1', 'TD');
INSERT INTO pointcontrole(idpoint, nom, statut, cleauthentification, idsalle)
  VALUES (1, 'PC-TD1', 'ACTIF', 'cle-test', 1);

-- Séance d'aujourd'hui, 09:00 - 10:30
INSERT INTO seance(idseance, date, heuredebut, heurefin, type, idenseignant, idsalle, idmatiere)
  VALUES (1, date('now','localtime'), '09:00:00', '10:30:00', 'TD', 1, 1, 1);
INSERT INTO seanceliste(idseance, idliste) VALUES (1, 1);

COMMIT;
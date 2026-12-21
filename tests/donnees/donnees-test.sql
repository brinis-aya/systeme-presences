-- Données fictives pour une base neuve créée avec schema-sqlite.sql.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

INSERT INTO personne (idpersonne, nom, prenom, email) VALUES
 (1, 'Martin', 'Nadia', 'nadia.martin@example.test'),
 (2, 'Diallo', 'Amina', 'amina.diallo@example.test'),
 (3, 'Benali', 'Yanis', 'yanis.benali@example.test'),
 (4, 'Barry', 'Mariam', 'mariam.barry@example.test'),
 (5, 'Said', 'Lina', 'lina.said@example.test'),
 (6, 'Traore', 'Moussa', 'moussa.traore@example.test');

-- Valeur fictive sans mot de passe utilisable, réservée aux tests de données.
INSERT INTO utilisateur (idpersonne, login, motdepassehash, statut) VALUES
 (1, 'enseignant_test', 'NON_CONFIGURE', 'ACTIF'),
 (2, 'etudiant_1', 'NON_CONFIGURE', 'ACTIF'),
 (3, 'etudiant_2', 'NON_CONFIGURE', 'ACTIF'),
 (4, 'etudiant_3', 'NON_CONFIGURE', 'ACTIF'),
 (5, 'etudiant_4', 'NON_CONFIGURE', 'ACTIF'),
 (6, 'etudiant_5', 'NON_CONFIGURE', 'ACTIF');
INSERT INTO enseignant (idpersonne, grade) VALUES (1, 'Maître assistant');
INSERT INTO etudiant (idpersonne, matricule) VALUES
 (2, 'TEST001'), (3, 'TEST002'), (4, 'TEST003'), (5, 'TEST004'), (6, 'TEST005');

INSERT INTO niveau (idniveau, libelle) VALUES (1, 'M2');
INSERT INTO specialite (idspecialite, libelle) VALUES (1, 'ISI');
INSERT INTO liste (idliste, nom, idniveau, idspecialite) VALUES
 (1, 'M2 ISI G1', 1, 1), (2, 'M2 ISI G2', 1, 1);
INSERT INTO appartenance (idetudiant, idliste) VALUES
 (2, 1), (3, 1), (4, 1), (5, 2), (6, 2);
INSERT INTO matiere (idmatiere, nom) VALUES (1, 'Bases de données');
INSERT INTO salle (idsalle, nom, type) VALUES (1, 'Salle TD 01', 'TD');

INSERT INTO seance (idseance, date, heuredebut, heurefin, type, etat,
                    idenseignant, idsalle, idmatiere)
VALUES (1, '2026-12-21', '08:00:00', '09:30:00', 'TD', 'PLANIFIEE', 1, 1, 1);
INSERT INTO seanceliste (idseance, idliste) VALUES (1, 1);

-- Exemples de présences pour la séance 1, avec un étudiant absent.
INSERT INTO presence (idpresence, heureentree, heuresortie, dureeeffective,
                      statut, idetudiant, idseance) VALUES
 (1, '2026-12-21 07:58:00', '2026-12-21 09:30:00', '01:32:00', 'PRESENT', 2, 1),
 (2, '2026-12-21 08:20:00', '2026-12-21 09:30:00', '01:10:00', 'EN_RETARD', 3, 1),
 (3, NULL, NULL, NULL, 'ABSENT', 4, 1);
UPDATE seance SET etat = 'TERMINEE' WHERE idseance = 1;
COMMIT;

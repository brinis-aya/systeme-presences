-- Données FICTIVES de la démo en ligne (GitHub Pages). Aucune donnée réelle.
INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1'),(3,'M2');
INSERT INTO specialite(id,nom) VALUES (1,'ISI'),(2,'Réseaux');
INSERT INTO matiere(id,nom) VALUES (1,'Génie logiciel'),(2,'Bases de données'),(3,'Réseaux avancés'),(4,'IA');
INSERT INTO salle(id,nom) VALUES (1,'Amphi A'),(2,'TD 12'),(3,'TP 3'),(4,'TD 14');
INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
  (1,'Benali','Karim','k.benali@demo.dz','kbenali','x'),
  (2,'Haddad','Nadia','n.haddad@demo.dz','nhaddad','x');
INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES
  (1,'0001','Amrani','Sara',2,1),(2,'0002','Belkacem','Yacine',2,1),(3,'0003','Cherif','Lina',2,1),
  (4,'0004','Djebbar','Amine',2,1),(5,'0005','Ferhat','Imane',2,2),(6,'0006','Ghali','Rayan',2,2);
INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1 ISI G1',2,1),(2,'M1 Réseaux G1',2,2);
INSERT INTO liste_etudiant VALUES (1,1),(1,2),(1,3),(1,4),(2,5),(2,6);
INSERT INTO seance(jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
  SELECT j.jour, c.debut, c.fin, c.ens, c.mat, c.salle, c.type, c.liste
  FROM (SELECT 'Dimanche' AS jour UNION ALL SELECT 'Lundi' UNION ALL SELECT 'Mardi'
        UNION ALL SELECT 'Mercredi' UNION ALL SELECT 'Jeudi' UNION ALL SELECT 'Samedi') j,
       (SELECT '08:00' AS debut,'09:30' AS fin,1 AS ens,1 AS mat,1 AS salle,3 AS type,1 AS liste
        UNION ALL SELECT '09:40','11:10',2,2,2,2,1
        UNION ALL SELECT '11:20','12:50',1,3,3,1,2
        UNION ALL SELECT '13:00','14:30',2,4,1,3,2
        UNION ALL SELECT '14:40','16:10',1,1,4,2,1) c;
INSERT INTO rapport(id,code,nom,date_saisie,statut,seance_id,matiere_id,liste_id) VALUES
  (1,'R1','Rapport 1','2026-12-13 08:10:00','SAISI_SEMAINE',1,1,1),
  (2,'R2','Rapport 2','2026-12-14 09:50:00','SAISI_SEMAINE',2,2,1),
  (3,'R3','Rapport 3','2026-12-15 11:30:00','AUTO_SAISI_SEMAINE',3,3,2);
INSERT INTO presence VALUES (1,1,'present'),(1,2,'present'),(1,3,'absent'),(1,4,'present'),
  (2,1,'present'),(2,2,'absent'),(2,3,'present'),(2,4,'present'),(3,5,'present'),(3,6,'absent');

-- Données FICTIVES de la démo en ligne (GitHub Pages). Aucune donnée réelle.
INSERT INTO niveau VALUES (1,'L3'),(2,'M1'),(3,'M2');
INSERT INTO specialite VALUES (1,'ISI'),(2,'Réseaux');
INSERT INTO matiere VALUES (1,'Génie logiciel'),(2,'Bases de données'),(3,'Réseaux avancés'),(4,'IA');
INSERT INTO salle VALUES (1,'Amphi A','AMPHITHEATRE'),(2,'TD 12','TD'),(3,'TP 3','TP'),(4,'TD 14','TD');
INSERT INTO personne(idpersonne,nom,prenom,email) VALUES
  (1,'Benali','Karim','k.benali@demo.dz'),(2,'Haddad','Nadia','n.haddad@demo.dz'),
  (11,'Amrani','Sara','s.amrani@demo.dz'),(12,'Belkacem','Yacine','y.belkacem@demo.dz'),(13,'Cherif','Lina','l.cherif@demo.dz'),
  (14,'Djebbar','Amine','a.djebbar@demo.dz'),(15,'Ferhat','Imane','i.ferhat@demo.dz'),(16,'Ghali','Rayan','r.ghali@demo.dz');
INSERT INTO utilisateur(idpersonne,login,motdepassehash,statut)
  SELECT idpersonne, CASE idpersonne WHEN 1 THEN 'kbenali' WHEN 2 THEN 'nhaddad' ELSE printf('%04d', idpersonne - 10) END, 'NON_CONFIGURE', 'ACTIF' FROM personne;
INSERT INTO enseignant(idpersonne) VALUES (1),(2);
INSERT INTO etudiant SELECT idpersonne, login FROM utilisateur WHERE idpersonne > 10;
INSERT INTO liste VALUES (1,'M1 ISI G1',2,1),(2,'M1 Réseaux G1',2,2);
INSERT INTO appartenance VALUES (11,1),(12,1),(13,1),(14,1),(15,2),(16,2);
-- cinq séances par jour de cours de la semaine en cours (dimanche à jeudi, et samedi)
INSERT INTO seance(idseance,date,heuredebut,heurefin,idenseignant,idmatiere,idsalle,type)
  SELECT j.n * 5 + c.k, date('now','localtime','-6 days','weekday 0','+' || j.n || ' days'), c.debut, c.fin, c.ens, c.mat, c.salle, c.type
  FROM (SELECT 0 AS n UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 6) j,
       (SELECT 1 AS k,'08:00:00' AS debut,'09:30:00' AS fin,1 AS ens,1 AS mat,1 AS salle,'COURS' AS type
        UNION ALL SELECT 2,'09:40:00','11:10:00',2,2,2,'TD'
        UNION ALL SELECT 3,'11:20:00','12:50:00',1,3,3,'TP'
        UNION ALL SELECT 4,'13:00:00','14:30:00',2,4,1,'COURS'
        UNION ALL SELECT 5,'14:40:00','16:10:00',1,1,4,'TD') c;
INSERT INTO seanceliste SELECT idseance, CASE WHEN idseance % 5 IN (3, 4) THEN 2 ELSE 1 END FROM seance;
INSERT INTO presence(idseance,idetudiant,statut) VALUES
  (1,11,'PRESENT'),(1,12,'EN_RETARD'),(1,13,'ABSENT'),(1,14,'PRESENT'),
  (2,11,'PRESENT'),(2,12,'ABSENT'),(2,13,'PRESENT'),(2,14,'PRESENT'),(3,15,'PRESENT'),(3,16,'ABSENT');
UPDATE seance SET etat = 'TERMINEE' WHERE idseance <= 3;

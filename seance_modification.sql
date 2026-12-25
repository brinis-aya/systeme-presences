-- La séance 46 passe de 13:00 - 14:00 à 15:00 - 16:00
UPDATE seance SET heuredebut = '15:00:00', heurefin = '16:00:00'
 WHERE idseance = 46 AND heurearriveeenseignant IS NULL;

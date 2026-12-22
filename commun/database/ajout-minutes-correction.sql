-- À exécuter UNE SEULE FOIS sur la base de test de référence.
-- Conserve les minutes saisies manuellement sans modifier les horaires de badgeage.
BEGIN TRANSACTION;
ALTER TABLE correction ADD COLUMN ancienminutes INTEGER CHECK (ancienminutes >= 0);
ALTER TABLE correction ADD COLUMN nouveauminutes INTEGER CHECK (nouveauminutes >= 0);
COMMIT;

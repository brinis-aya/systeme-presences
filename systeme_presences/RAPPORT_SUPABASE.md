# Rapport — connexion Supabase/Postgres

## Contexte et décision prise avec vous

Le méga-prompt fourni décrivait un schéma à badges/IoT (`personne`, `badge`, `pointcontrole`,
`tentativeacces`, `procesverbal`, `notification`, `seuil`, `correction`...) qui ne correspond à
aucune table du projet ZIP réel. Le ZIP contient une application **Python/Flet + SQLite** déjà
construite (migrée depuis une ancienne version JavaFX/OrientDB), avec son propre schéma
(`niveau`, `specialite`, `matiere`, `salle`, `responsable`, `enseignant`, `etudiant`, `liste`,
`seance`, `rapport`, `presence`). Vous avez choisi de **continuer cette application existante**
et de la connecter à Supabase/Postgres, sans repartir sur le schéma à badges.

## Ce qui a été fait

1. **Sécurité immédiate** : avertissement sur la clé secrète et le JWT `service_role` collés en
   clair dans la conversation — à régénérer dans Supabase.
2. **Schéma Postgres** (`commun/database/schema_postgres.sql`) : traduction fidèle de
   `schema.sql` (mêmes tables, colonnes, contraintes). Ajouts :
   - RG-11 (pas deux séances simultanées pour une salle ou un enseignant) appliqué aussi côté
     base via un déclencheur (`trg_seance_conflit`), en plus du contrôle applicatif existant.
   - RLS activé par défaut sur toutes les tables (politique permissive pour le rôle serveur
     unique utilisé par l'application ; à durcir si vous ajoutez Supabase Auth plus tard).
3. **Couche de connexion double** (`commun/database/connexion.py`) : `connecter()` bascule
   automatiquement sur Postgres si `DATABASE_URL`/`SUPABASE_DB_URL` est définie et qu'aucun
   chemin SQLite explicite n'est demandé ; sinon comportement SQLite d'origine inchangé. Les
   repositories existants n'ont **pas été réécrits** : `ConnexionPostgres` traduit `?` → `%s` et
   utilise `psycopg2.extras.DictCursor`, dont les lignes (`DictRow`) se comportent comme
   `sqlite3.Row` (accès par position **et** par nom), ce qui préserve tout le code existant
   (`r[0]`, `r["colonne"]`, `tuple(r)`).
4. **Correction d'une requête non portable** : `compter_presences()` utilisait
   `SUM(statut = 'present')`, valide sous SQLite (booléen = entier) mais qui échoue sous
   Postgres (`SUM()` refuse un `boolean`). Réécrite en `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`,
   portable sur les deux moteurs — comportement inchangé, vérifié par les tests existants.
5. **Scripts** :
   - `commun/database/init_db_pg.py` : crée le schéma sur Supabase.
   - `commun/database/migrer_vers_supabase.py` : copie les données réelles de
     `data/presences.db` vers Supabase, table par table dans l'ordre des FK, sans donnée
     fictive, rejouable (TRUNCATE + réinsertion par table).
6. **Configuration** : `requirements.txt` (+`psycopg2-binary`, `python-dotenv`), `.env.example`,
   `.gitignore` (+`.env`), `README.md` mis à jour avec la procédure complète.

## Testé

- Les **218 tests existants** passent toujours, inchangés, en mode SQLite (`python -m pytest -q`).
- Vérification manuelle (sans serveur Postgres réel disponible dans cet environnement) :
  - `connecter()` sans argument bascule bien vers Postgres dès que `DATABASE_URL` est définie.
  - `connecter(chemin=...)` reste SQLite même si `DATABASE_URL` est définie (n'affecte jamais
    les tests).
  - `psycopg2.extras.DictCursor` confirmé : `DictRow` hérite de `list` et supporte l'accès par
    position et par nom — comportement identique à `sqlite3.Row`.

## Non testé / limitations restantes

- **Aucune connexion Postgres réelle n'a pu être testée ici** : cet environnement n'a pas accès
  réseau à Supabase. À faire de votre côté : `python -m commun.database.init_db_pg`, puis
  `python -m commun.database.migrer_vers_supabase`, puis lancer l'application et vérifier
  l'écran de connexion et le tableau de bord avec vos vraies données.
- Le déclencheur SQL `trg_seance_conflit` n'a pas pu être exécuté/testé réellement (syntaxe
  PL/pgSQL relue mais non validée par un vrai Postgres) — à vérifier à la création du schéma.
- Les sections 4 à 14 de votre méga-prompt (groupes, emplois du temps avec import/export,
  seuils, statistiques avancées, notifications, PV, historiques, consultation
  enseignants/salles...) correspondent à des écrans **non encore codés** dans le ZIP (menu
  "en préparation" pour 7 des 9 sections du Responsable). Cette tâche s'est concentrée sur la
  connexion à Supabase elle-même, qui était le point bloquant commun à tout le reste ; dites-moi
  par quel module continuer (ex. Listes/groupes, ou Emplois du temps) et je le développerai
  en réutilisant cette même couche de connexion.

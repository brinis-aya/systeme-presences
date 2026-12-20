# Système de présences — Python / Flet / SQLite

Migration de l'ancienne version JavaFX + OrientDB. Deux applications, une seule base SQLite.

```
commun/            code partagé : database/ models/ repositories/ utils/
app_responsable/   services/ controllers/ views/    (en cours)
app_enseignant/    services/ controllers/ views/    (à venir)
data/presences.db  base partagée (non versionnée)
tests/
```

## Commandes
    pip install -r requirements.txt
    python -m commun.database.init_db          # crée data/presences.db (refuse d'écraser) — mode hors-ligne/tests
    python -m pytest -q                        # tests du schéma

Variable `PRESENCES_DB` : chemin alternatif de la base SQLite (les deux applications doivent pointer vers le même fichier).

## Connexion à Supabase (production)

L'application se connecte directement à la base Postgres de Supabase (et non à son API REST) :
l'accès au schéma relationnel complet (jointures, agrégations) est plus simple et plus rapide en
SQL direct. Les repositories (`commun/repositories/`) sont inchangés : ils fonctionnent à
l'identique sur SQLite et sur Postgres, grâce à `commun/database/connexion.py` qui choisit le
bon mode automatiquement.

1. **Copier `.env.example` en `.env`** et renseigner `DATABASE_URL` avec la chaîne de connexion
   Postgres de votre projet Supabase (Project Settings → Database → Connection string → URI).
   N'y mettez que l'utilisateur `postgres` et son mot de passe de connexion base de données —
   jamais les clés API (`anon`, `publishable`, `service_role`) : elles ne servent pas ici.
2. **Créer le schéma côté Supabase** (une seule fois) :
       python -m commun.database.init_db_pg
3. **(Optionnel) Migrer les données existantes** depuis `data/presences.db` vers Supabase :
       python -m commun.database.migrer_vers_supabase
   Le script copie les lignes réelles telles quelles (aucune donnée fictive), table par table,
   dans l'ordre des clés étrangères, et est rejouable sans dupliquer.
4. **Lancer l'application** : dès que `DATABASE_URL` est définie (dans l'environnement ou `.env`),
   `python -m app_responsable` utilise Supabase. Sans `DATABASE_URL`, elle retombe automatiquement
   sur la base SQLite locale (mode hors-ligne).

Sécurité :
- Ne commitez jamais `.env` (déjà dans `.gitignore`).
- `DATABASE_URL` utilise l'utilisateur `postgres` (équivalent à la clé `service_role` en droits :
  accès complet, RLS contourné) — c'est attendu ici puisque l'application s'exécute côté serveur,
  jamais dans un navigateur ou un dépôt public.
- Si une clé secrète ou un mot de passe de base a pu fuiter (collé en clair quelque part, par
  exemple), régénérez-le depuis le tableau de bord Supabase (Project Settings → API / Database).

## Lancer l'application Responsable (web)
    python -m app_responsable                      # ouvre http://127.0.0.1:8550 dans le navigateur
    python -m app_responsable --sans-navigateur --host 0.0.0.0 --port 8550   # serveur accessible sur le réseau
    python -m app_responsable --sans-cdn            # moteur de rendu servi localement (réseau sans Internet)
Compte actuel issu de la migration : `admin` (mot de passe d'origine conservé, stocké haché).

## Ajouter un écran à l'application Responsable
Les 9 sections sont déclarées dans `app_responsable/navigation.py`. Pour migrer une section : écrire sa vue
(`app_responsable/views/…`), son contrôleur et son service, puis renseigner `fabrique=` de la `Section`
correspondante (fonction `page -> contrôle Flet`). Tant que `fabrique` est vide, l'écran « en préparation » s'affiche.
La structure principale (sidebar rétractable, barre supérieure, zone centrale, déconnexion) est dans `commun/utils/coque.py`
et sera réutilisée telle quelle par l'application Enseignant.

## Tableau de bord (règles de calcul)
- Cours en cours : séance du jour actuel avec `heure_debut <= heure actuelle < heure_fin`.
- Salle libre : salle sans cours en cours à cet instant.
- Taux de présence : présents / (présents + absents) sur toute la table `presence`, arrondi au plus proche (0,5 vers le haut).
  Affiché « — » tant qu'aucune présence n'est enregistrée (jamais 0 % par défaut).
- Activité récente : les 10 dernières présences saisies. Actualisation automatique toutes les 60 s tant que l'écran est affiché.

## Règles de code
- Le SQL n'est écrit que dans `commun/repositories/`.
- Les services portent les règles métier ; les vues Flet n'accèdent jamais à la base.
- Toute connexion passe par `commun.database.connexion.connecter()` (clés étrangères activées).

## Migration des données OrientDB (étape terminée)
    python -m commun.database.migration [--force]   # importe data/exports_orientdb/presences_rar.json
Produit `data/rapport_migration.md` (effectifs, corrections, anomalies, conflits, inventaire).
L'import est atomique, refuse une base non vide sans `--force` et ne supprime jamais une donnée sans la signaler.
`data/exports_orientdb/` contient l'export brut, l'export JSON propre et la sortie console d'origine (preuves).

## Tests
    python -m pytest -q            # 218 tests : schéma, migration, authentification, écrans, structure principale, tableau de bord, bout en bout web
Les tests de bout en bout démarrent un vrai serveur Flet sur une COPIE de la base et pilotent un client WebSocket
qui imite le navigateur. Ils ne contrôlent pas le rendu visuel (couleurs, alignements) : à vérifier à l'œil.

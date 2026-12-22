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
    python -m commun.database.init_db          # crée data/presences.db (refuse d'écraser)
    python -m commun.database.mise_a_jour --du AAAA-MM-JJ --semaines N   # convertit une base à l'ancien format, une seule fois (sauvegarde d'abord)
    python -m pytest -q                        # tests du schéma

Variable `PRESENCES_DB` : chemin alternatif de la base (les deux applications doivent pointer vers le même fichier).

## Base de données
`commun/database/schema.sql` est la version SQLite du schéma du projet (`schema (1).sql`, PostgreSQL) : mêmes tables, mêmes colonnes,
mêmes contraintes. S'y ajoutent seulement des index et les déclencheurs annoncés dans son en-tête (RG-14 / ES-07, un seul badge actif).
- Formats (SQLite compare des textes) : date `AAAA-MM-JJ`, heure `HH:MM:SS`, horodatage `AAAA-MM-JJ HH:MM:SS`.
- `personne` → `utilisateur` (login, mot de passe, statut) → `etudiant` / `enseignant` / `responsabledepartement` / `administrateur`.
  Un agent est une `personne` sans compte. Ne listez que `utilisateur.statut = 'ACTIF'` : un compte supprimé passe à `SUPPRIME`.
- Une `seance` a une date (plus de jour de la semaine) et un ou plusieurs groupes (`seanceliste`).
- Le niveau et la spécialité d'un étudiant viennent de ses groupes ; `vueetudiant` a une ligne **par groupe** : utilisez `DISTINCT`.

Convertir une base à l'ancien format (`migration/schema_v1.sql`) :

    python -m commun.database.mise_a_jour --du 2027-01-03 --semaines 14

Une séance hebdomadaire devient une séance datée par semaine (`--du` : premier jour, `--semaines` : 1 par défaut). La base est d'abord
copiée en `presences.avant-mise-a-jour-AAAAMMJJ-HHMMSS.db`, et la commande affiche tout ce qui est à vérifier ou n'a pas pu être repris.

## Lancer l'application Responsable (web)
    python -m app_responsable                      # ouvre http://127.0.0.1:8550 dans le navigateur
    python -m app_responsable --sans-navigateur --host 0.0.0.0 --port 8550   # serveur accessible sur le réseau
    python -m app_responsable --sans-cdn            # moteur de rendu servi localement (réseau sans Internet)
Compte issu de la migration : mot de passe d'origine conservé (haché). Si son identifiant était aussi celui d'un administrateur, la
conversion l'a renommé `<identifiant>_responsable` (identifiants uniques tous rôles confondus).

## Application Administrateur (web, port 8551)
    python -m commun.database.mise_a_jour --creer-admin admin   # crée un compte administrateur (nom, e-mail et mot de passe demandés)
    python -m app_admin                                         # http://127.0.0.1:8551 ; mêmes options --sans-navigateur / --sans-cdn

Écrans : utilisateurs (étudiants / enseignants / responsables), agents (+ import CSV/Excel), badges (associer, déclarer perdu, remplacer, réactiver pour la même personne),
salles (type, points de contrôle), points de contrôle (clé de l'équipement affichée une seule fois), niveaux (+ import), spécialités,
emplois du temps (consultation filtrée + import par date, répétition hebdomadaire possible, conflits salle/enseignant refusés), journal des accès, historique (corrections, actions).
Export Excel / PDF sur les listes. Blocage 5 échecs → 15 min, session expirée après 30 min d'inactivité.

À savoir pour les autres applications :
- `tentativeacces`, `correction`, `procesverbal`, `historiqueaction` sont en ajout seul (triggers) : le serveur local écrit `tentativeacces`,
  l'application Enseignant écrit `correction` ; l'administrateur les consulte.
- Une salle ou un point qui figure dans `tentativeacces` ne peut plus être supprimé (point : le désactiver).
- `SalleService.verifier_point(identifiant, cle)` vérifie la clé d'un équipement (ES-06) ; `tracer()` (`historique_repository`) trace une action
  dans la même transaction.

## Application Enseignant (web, port 8553)

    python -m pip install -r requirements.txt      # reportlab en plus, pour les exports PDF
    python -m app_enseignant.main

La connexion utilise le compte créé par l'administrateur (page Utilisateurs, onglet Enseignants). Sur une base convertie avant
l'ajout des minutes de correction, l'application demande de relancer une fois `python -m commun.database.mise_a_jour`.

## Serveur local et simulateur RFID (port 8552)
    $env:PRESENCES_DB = "$env:TEMP\essai.db"     # toujours une copie : passages et PV sont définitifs
    python -m commun.database.mise_a_jour --chemin "$env:TEMP\essai.db" --du 2026-12-20 --semaines 4   # seulement si la copie est à l'ancien format
    python -m serveur_local.simulateur             # http://127.0.0.1:8552

Le simulateur est un point de contrôle virtuel : choisir le point (créé dans l'espace Administrateur), le lecteur
d'entrée ou de sortie, un badge (associé dans l'espace Administrateur) ou un UID tapé, et régler l'horloge simulée.
Il refuse `data/presences.db` sauf avec `--base-reelle`.

Règles appliquées par `serveur_local/services/serveur_local_service.py` (`ServeurLocal.badger`, `traiter_echeances`) :
cartes invalides / désactivées, enseignant de 15 min avant à la fin de sa séance, étudiant seulement si son groupe a la séance
et si l'enseignant a badgé, agents à tout moment, Présent / En retard (15 min), pas de doublon, sortie jamais bloquée,
Absent en fin de séance, Sortie non badgée (+10 min), Enseignant absent (+30 min, notifié), PV d'absence collective
(aucun étudiant 15 min après l'arrivée de l'enseignant). Seuils : table `seuil`, sinon les valeurs du cahier (classe `Seuils`).
Tables : `tentativeacces` (tentatives d'entrée), `presence` (entrée, sortie, durée, statut), `seance` (état, arrivée de l'enseignant),
`notification` (une par responsable), `procesverbal`. `tentativeacces` n'a pas de colonne de sens : une sortie n'est écrite que dans
`presence.heuresortie`, et la sortie d'un enseignant ou d'un agent n'est pas enregistrée.
Non fait : API REST HTTPS des boîtiers (ES-06, `SalleService.verifier_point` est prêt), synchronisation avec le serveur en ligne,
e-mails, écrans Responsable des notifications / PV / seuils.

## Ajouter un écran à l'application Responsable
Les 9 sections sont déclarées dans `app_responsable/navigation.py`. Pour migrer une section : écrire sa vue
(`app_responsable/views/…`), son contrôleur et son service, puis renseigner `fabrique=` de la `Section`
correspondante (fonction `page -> contrôle Flet`). Tant que `fabrique` est vide, l'écran « en préparation » s'affiche.
La structure principale (sidebar rétractable, barre supérieure, zone centrale, déconnexion) est dans `commun/utils/coque.py`
et sera réutilisée telle quelle par l'application Enseignant.

## Tableau de bord (règles de calcul)
- Cours en cours : séance de la date du jour avec `heuredebut <= heure actuelle < heurefin`.
- Salle libre : salle sans cours en cours à cet instant.
- Taux de présence : présents (en retard compris) / (présents + absents) sur toute la table `presence`, arrondi au plus proche (0,5 vers le haut).
  Affiché « — » tant qu'aucune présence n'est enregistrée (jamais 0 % par défaut).
- Activité récente : les 10 dernières présences enregistrées. Actualisation automatique toutes les 60 s tant que l'écran est affiché.

## Règles de code
- Le SQL n'est écrit que dans `commun/repositories/`.
- Les services portent les règles métier ; les vues Flet n'accèdent jamais à la base.
- Toute connexion passe par `commun.database.connexion.connecter()` (clés étrangères activées).

## Migration des données OrientDB (étape terminée)
    python -m commun.database.migration [--db FICHIER] [--force]   # importe data/exports_orientdb/presences_rar.json (ancien format, à convertir ensuite)
Produit `data/rapport_migration.md` (effectifs, corrections, anomalies, conflits, inventaire).
L'import est atomique, refuse une base non vide sans `--force` et ne supprime jamais une donnée sans la signaler.
`data/exports_orientdb/` contient l'export brut, l'export JSON propre et la sortie console d'origine (preuves).

## Tests
    python -m pytest -q            # schéma, conversion, migration, authentification, écrans, structure principale, tableau de bord, bout en bout web
Les tests de bout en bout démarrent un vrai serveur Flet sur une COPIE de la base et pilotent un client WebSocket
qui imite le navigateur. Ils ne contrôlent pas le rendu visuel (couleurs, alignements) : à vérifier à l'œil.

## Démo en ligne (GitHub Pages)
https://brinis-aya.github.io/systeme-presences-demo/ — connexion `demo` / `demo`.
L'application tourne dans le navigateur (Pyodide) avec une base SQLite propre à chaque visiteur, remplie de
données fictives (`commun/database/demo.sql`) : rien n'est partagé ni conservé. Premier chargement lent (~20 s).
Mettre à jour la démo :
    python scripts/publier_demo.py ../demo-build     # n'embarque jamais data/ (données réelles)
puis pousser le contenu de `../demo-build` sur la branche main de `brinis-aya/systeme-presences-demo` (dépôt public).

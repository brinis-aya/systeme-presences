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
    python -m pytest -q                        # tests du schéma

Variable `PRESENCES_DB` : chemin alternatif de la base (les deux applications doivent pointer vers le même fichier).

## Lancer l'application Responsable (web)
    python -m app_responsable                      # ouvre http://127.0.0.1:8550 dans le navigateur
    python -m app_responsable --sans-navigateur --host 0.0.0.0 --port 8550   # serveur accessible sur le réseau
    python -m app_responsable --sans-cdn            # moteur de rendu servi localement (réseau sans Internet)
Compte actuel issu de la migration : `admin` (mot de passe d'origine conservé, stocké haché).

## Application Administrateur (web, port 8551)
    python -m commun.database.mise_a_jour                       # ajoute les tables d'administration (copie de sauvegarde d'abord)
    python -m commun.database.mise_a_jour --creer-admin admin   # crée un compte administrateur (mot de passe demandé, 8 car. min.)
    python -m app_admin                                         # http://127.0.0.1:8551 ; mêmes options --sans-navigateur / --sans-cdn

La mise à jour est **additive et idempotente** : aucune table existante n'est modifiée, `data/presences.db` est d'abord copié en
`presences.avant-mise-a-jour-AAAAMMJJ-HHMMSS.db`. Tables ajoutées (bloc « ADMINISTRATION » de `schema.sql`) :
`administrateur`, `agent`, `badge`, `point_controle`, `salle_type`, `etudiant_compte`, `etudiant_archive`, `enseignant_archive`,
`journal_acces`, `historique_correction`, `historique_action`, et les vues `etudiant_actif` / `enseignant_actif`.

Écrans : utilisateurs (étudiants / enseignants / responsables), agents (+ import CSV/Excel), badges (associer, déclarer perdu, remplacer),
salles (type, points de contrôle), points de contrôle (clé de l'équipement affichée une seule fois), niveaux (+ import), spécialités,
emplois du temps (consultation filtrée + import, conflits salle/enseignant refusés), journal des accès, historique (corrections, actions).
Export Excel / PDF sur les listes. Blocage 5 échecs → 15 min, session expirée après 30 min d'inactivité.

À savoir pour les autres applications :
- Un étudiant / enseignant supprimé alors qu'il a un historique est **archivé** (pas effacé) : listez via `etudiant_actif` / `enseignant_actif`.
- `journal_acces`, `historique_correction`, `historique_action` sont en ajout seul (triggers) : le serveur local écrit `journal_acces`,
  l'application Enseignant écrit `historique_correction` lors d'une correction ; l'administrateur les consulte.
- `SalleService.verifier_point(identifiant, cle)` vérifie la clé d'un équipement (ES-06) ; `tracer()` (`historique_repository`) trace une action
  dans la même transaction.

## Serveur local et simulateur RFID (port 8552)
    $env:PRESENCES_DB = "$env:TEMP\essai.db"     # toujours une copie : passages et PV sont définitifs
    python -m commun.database.mise_a_jour          # ajoute aussi les tables du serveur local
    python -m serveur_local.simulateur             # http://127.0.0.1:8552

Le simulateur est un point de contrôle virtuel : choisir le point (créé dans l'espace Administrateur), le lecteur
d'entrée ou de sortie, un badge (associé dans l'espace Administrateur) ou un UID tapé, et régler l'horloge simulée.
Il refuse `data/presences.db` sauf avec `--base-reelle`.

Règles appliquées par `serveur_local/services/serveur_local_service.py` (`ServeurLocal.badger`, `traiter_echeances`) :
cartes invalides / désactivées, enseignant de 15 min avant à la fin de sa séance, étudiant seulement si son groupe a la séance
et si l'enseignant a badgé, agents à tout moment, Présent / En retard (15 min), pas de doublon, sortie jamais bloquée,
Absent en fin de séance, Sortie non badgée (+10 min), Enseignant absent (+30 min, notifié), PV d'absence collective
(aucun étudiant 15 min après l'arrivée de l'enseignant). Seuils dans la classe `Seuils`.
Tables : `seance_jour` (séance datée), `pointage` (entrée, sortie, statut), `notification`, `pv_absence` (immuable).
Non fait : API REST HTTPS des boîtiers (ES-06, `SalleService.verifier_point` est prêt), synchronisation avec le serveur en ligne,
e-mails, écrans Responsable des notifications / PV, report des pointages vers `rapport` / `presence` (tableau de bord).

## Application Responsable : sections et écrans
Les 13 sections (reprises de la version TypeScript de référence) sont déclarées dans `app_responsable/navigation.py`
(`SECTIONS` pour le menu, `ECRANS` pour les écrans, `sections_pour(contexte)` pour lier les écrans à la session).
Chaque écran vit dans `app_responsable/views/`, sa règle métier dans `app_responsable/services/`, son SQL dans
`commun/repositories/`. Les listes utilisent l'écran générique `commun/utils/ecran_liste.py` (aussi utilisé par l'administrateur).
Pédagogie : emploi du temps (liste ou semaine par enseignant, groupe, salle ; conflits signalés), groupes et membres, matières.
Consultation : étudiants, enseignants, salles. Suivi : notifications, PV, corrections. Analyse : rapports (8 modèles, Excel, PDF).
Configuration : seuils (table `parametre_seuil`, rejouée par `mise_a_jour`), profil et mot de passe.
La structure principale (sidebar rétractable, barre supérieure, zone centrale, déconnexion) est dans `commun/utils/coque.py`
et sera réutilisée telle quelle par l'application Enseignant.
Au lancement, le Responsable complète automatiquement une base ancienne (tables manquantes seulement) : une copie
`presences.avant-mise-a-jour-AAAAMMJJ-HHMMSS.db` est créée dans `data/` avant la modification. La commande
`python -m commun.database.mise_a_jour` reste disponible pour faire cette opération à la main.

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
    python -m pytest -q            # tests : schéma, migration, authentification, écrans, Responsable, bout en bout web
Les tests de bout en bout démarrent un vrai serveur Flet sur une COPIE de la base et pilotent un client WebSocket
qui imite le navigateur. Ils ne contrôlent pas le rendu visuel (couleurs, alignements) : à vérifier à l'œil.

## Démo en ligne (GitHub Pages)
https://brinis-aya.github.io/systeme-presences-demo/ — connexion `demo` / `demo`.
L'application tourne dans le navigateur (Pyodide) avec une base SQLite propre à chaque visiteur, remplie de
données fictives (`commun/database/demo.sql`) : rien n'est partagé ni conservé. Premier chargement lent (~20 s).
Mettre à jour la démo :
    python scripts/publier_demo.py ../demo-build     # n'embarque jamais data/ (données réelles)
puis pousser le contenu de `../demo-build` sur la branche main de `brinis-aya/systeme-presences-demo` (dépôt public).

# Système de Gestion des Présences

Application de bureau pour les enseignants : elle remplace la feuille d'appel papier. L'enseignant se connecte, voit ses séances du jour, ouvre la liste d'une séance, scanne les cartes RFID des étudiants (ou saisit leur matricule), et la présence est enregistrée automatiquement. Les statistiques de présence par matière et l'export Excel sont intégrés.

## Fonctionnalités

- **Connexion enseignant** : identifiant + mot de passe, mots de passe hachés en SHA-256.
- **Tableau de bord** : séances du jour, nombre de séances, accès rapide aux listes.
- **Emploi du temps** : grille hebdomadaire par créneau, couleur selon le type de séance (cours, TD, TP), détection de la séance en cours.
- **Prise de présence** : scan RFID ou saisie du matricule, chronomètre de séance, pause, compteur présents/total, absences marquées automatiquement, **sauvegarde automatique toutes les 2 minutes**.
- **Listes d'étudiants** : recherche, filtrage, séances groupées par matière.
- **Statistiques** : taux de présence par matière et par période, diagrammes circulaires et en barres.
- **Export Excel** des rapports de présence (.xlsx).
- **Profil** : modification des informations de l'enseignant.

## Technologies

| Domaine | Outils |
|---|---|
| Langage | Java 17 |
| Interface | JavaFX 17 (Controls, graphiques PieChart / BarChart) |
| Base de données | OrientDB 3.2 (NoSQL multi-modèle, graphe + documents), mode serveur distant |
| Export | Apache POI 5.2 (fichiers Excel .xlsx) |
| Sécurité | Hachage SHA-256 (`MessageDigest`), validation des champs et des e-mails |
| Matériel | Lecteur RFID (saisie clavier du badge) |

## Architecture

Organisation **MVC + DAO** (~6 500 lignes de Java) :

```
src/
├── App.java          point d'entrée JavaFX
├── Model/            Enseignant, Etudiant, Liste, Seance, Rapport, Statistiques
├── DAO/              interfaces IxxxDAO + implémentations OrientDB (requêtes SQL OrientDB)
├── Controller/       logique métier : authentification, accueil, emploi du temps, étudiants, statistiques
├── View/             écrans JavaFX (connexion, interface enseignant, panneaux, dialogue de saisie)
└── Utils/            DatabaseManager (singleton de connexion), dates, styles, validation
```

- **DAO avec interfaces** : on peut changer de base de données sans toucher aux contrôleurs.
- **Singleton** pour la connexion à la base.
- Les présences d'une séance sont stockées dans un rapport par matière et par liste.

## Lancer le projet

Les bibliothèques (`lib/`, ~580 Mo) et les fichiers compilés (`bin/`) ne sont pas dans le dépôt.

1. Installer Java 17 et télécharger dans `lib/` :
   - JavaFX SDK 17 → `lib/javafx-sdk-17.0.17/`
   - OrientDB community 3.2.45 (jars client/core/jdbc) → `lib/`
   - Apache POI 5.2.4 (poi, poi-ooxml et dépendances) → `lib/`
2. Démarrer un serveur OrientDB local avec une base `Presences` (identifiants dans `src/Utils/DatabaseManager.java`).
3. Lancer `compiler.bat` : il compile puis démarre l'application.

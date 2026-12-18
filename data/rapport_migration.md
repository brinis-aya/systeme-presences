# Rapport de migration OrientDB → SQLite

- Généré le : 2026-12-09 17:21
- Source : base `Presences` de l'archive `appResponsableVF.rar` (OrientDB 3.2.45, travail sur copie)
- SHA-256 de l'archive d'origine : `fcf5e6c3bc043255a84a552639d6093abb9da3fcb54f21f642bbcd7323b69c2f`
- Destination : `data/presences.db`
- **Résultat global : SUCCÈS — toutes les vérifications passent**

## 1. Effectifs

| Table SQLite | OrientDB (console) | Export JSON | SQLite | État |
|---|---|---|---|---|
| type_seance | 3 | 3 | 3 | ✔ |
| niveau | 5 | 5 | 5 | ✔ |
| specialite | 4 | 4 | 4 | ✔ |
| matiere | 1 | 1 | 1 | ✔ |
| salle | 1 | 1 | 1 | ✔ |
| responsable | 1 | 1 | 1 | ✔ |
| enseignant | 1 | 1 | 1 | ✔ |
| etudiant | 5 | 5 | 5 | ✔ |
| liste | 4 | 4 | 4 | ✔ |
| seance | 6 | 6 | 6 | ✔ |
| liste_etudiant | — | 10 | 10 | ✔ |
| rapport | 0 | 0 | 0 | ✔ |
| presence | — | 0 | 0 | ✔ |

`liste_etudiant` remplace le champ `Liste.etudiants` : l'effectif source est le nombre total de liens. `rapport` et `presence` sont vides car la source ne contient aucun rapport.

## 2. Contrôles

| Contrôle | État | Détail |
|---|---|---|
| PRAGMA integrity_check | ✔ |  |
| PRAGMA foreign_key_check (clés étrangères) | ✔ | 0 violation(s) |
| Effectifs : SQLite = export source pour chaque table | ✔ |  |
| Effectifs : export JSON = console OrientDB pour chaque classe | ✔ | 12 classes comparées |
| Fidélité : chaque champ relu dans SQLite = source (après normalisations) | ✔ | 0 différence(s) |
| Doublons (hors casse et espaces) dans les colonnes uniques | ✔ | aucun |
| Étudiants de chaque liste = niveau et spécialité de la liste | ✔ | tous cohérents |
| Conflits de salle réels (règle corrigée) sur les séances importées | ✔ | 0 conflit(s) ; 3 paire(s) consécutive(s) autorisée(s) |

## 3. Corrections de format effectuées

| Table | Id | Champ | Avant | Après | Raison |
|---|---|---|---|---|---|
| type_seance | 1 | id |  | 1 | le type « TP » n'avait pas d'identifiant numérique ; attribué dans l'ordre des @rid |
| type_seance | 2 | id |  | 2 | le type « TD » n'avait pas d'identifiant numérique ; attribué dans l'ordre des @rid |
| type_seance | 3 | id |  | 3 | le type « COUR » n'avait pas d'identifiant numérique ; attribué dans l'ordre des @rid |
| responsable | 1 | id |  | 1 | aucun idResponsable dans la source ; attribué dans l'ordre des @rid |
| responsable | 1 | mot_de_passe | texte en clair | pbkdf2_sha256$… (avec sel) | sécurisation validée |
| enseignant | 2 | mot_de_passe | SHA-256 sans sel | legacy_sha256$… (converti à la 1re connexion) | hachage hérité conservé, jamais en clair |
| seance | 1 | heure_debut | 8:00 | 08:00 | format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00) |
| seance | 1 | heure_fin | 9:30 | 09:30 | format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00) |
| seance | 2 | heure_debut | 9:30 | 09:30 | format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00) |
| seance | 3 | jour | dimanche | Dimanche | majuscule initiale (valeurs autorisées : Dimanche…Samedi) |
| seance | 3 | heure_debut | 8:00 | 08:00 | format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00) |
| seance | 3 | heure_fin | 9:30 | 09:30 | format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00) |

## 4. Champs non repris (valeurs conservées dans `data/exports_orientdb/presences_rar.json`)

| Classe | @rid | Champ | Valeur | Raison |
|---|---|---|---|---|
| Etudiant | #35:1 | speacialite | ISI | champ absent du schéma Java déclaré ; valeur conservée dans l'export JSON |
| Etudiant | #36:0 | speacialite | ISI | champ absent du schéma Java déclaré ; valeur conservée dans l'export JSON |
| Etudiant | #37:0 | speacialite | ISI | champ absent du schéma Java déclaré ; valeur conservée dans l'export JSON |
| Etudiant | #38:0 | speacialite | ISI | champ absent du schéma Java déclaré ; valeur conservée dans l'export JSON |

## 5. Anomalies et points à valider

Aucune anomalie bloquante : aucun enregistrement rejeté, aucun lien cassé.

**Éléments d'apparence test (heuristique : noms très courts ; conservés tels quels, à valider par vous) :**

- étudiant 1 « FF YY » (matricule 3)
- liste 4 « f »
- matière 1 « cal »
- enseignant 2 « A A » (a@gmail.com)

**Observations (aucune action effectuée) :**

- Étudiants sans liste : ['FF YY (id 1)']
- Listes sans étudiant : aucune
- Listes sans séance : aucune
- Référentiels non utilisés : {'niveau': ['L2', 'L3', 'M2'], 'specialite': ['reseau', 'si'], 'type_seance': []}
- Homonymes (étudiants) : aucun ; (enseignants) : aucun

## 6. Conflits sur les séances importées

- Séances analysées : 6
- **Conflits de salle réels (règle corrigée : chevauchement strict)** : aucun
- Séances consécutives dans la même salle, autorisées : 3 paire(s) [(1, 2, 'M1', 'Lundi', '09:30'), (2, 4, 'M1', 'Lundi', '11:00'), (5, 6, 'M1', 'Lundi', '15:00')]
- Paires que l'ancienne règle Java (bornes incluses) aurait refusées : 3 [(1, 2), (2, 4), (5, 6)]
- Information (non vérifié par la version Java, aucune règle ajoutée) — chevauchements d'enseignant : aucun ; de liste : aucun

## 7. Inventaire des données importées

### Niveaux

| id | nom |
|---|---|
| 1 | L1 |
| 2 | L2 |
| 3 | L3 |
| 4 | M1 |
| 5 | M2 |

### Spécialités

| id | nom |
|---|---|
| 2 | isi |
| 3 | reseau |
| 4 | ia |
| 5 | si |

### Matières

| id | nom |
|---|---|
| 1 | cal |

### Salles

| id | nom |
|---|---|
| 1 | M1 |

### Types de séance

| id | valeur |
|---|---|
| 1 | TP |
| 2 | TD |
| 3 | COUR |

### Comptes responsables

| id | username | format du mot de passe |
|---|---|---|
| 1 | admin | pbkdf2_sha256… |

### Enseignants

| id | nom | prénom | email | username | format du mot de passe |
|---|---|---|---|---|---|
| 2 | A | A | a@gmail.com | a_2 | legacy_sha256… |

### Étudiants

| id | matricule | nom | prénom | niveau | spécialité |
|---|---|---|---|---|---|
| 1 | 3 | FF | YY | L1 | ia |
| 37276410 | 0005860906 | BOUCEBAH | ROUMAISA | M1 | isi |
| 37276711 | 0008737525 | HABBES | SARAH | M1 | isi |
| 37287505 | 0011537211 | BENCHAIB | CHAIMAA | M1 | isi |
| 37288601 | 0001477051 | MEKEMECHE | AYA | M1 | isi |

### Listes

| id | nom | niveau | spécialité | étudiants |
|---|---|---|---|---|
| 1 | M1_ISIS | M1 | isi | 4 |
| 2 | GROUPE1_ISI | M1 | isi | 3 |
| 3 | ISIS | M1 | isi | 1 |
| 4 | f | M1 | isi | 2 |

### Séances

| id | jour | début | fin | enseignant | matière | salle | type | liste |
|---|---|---|---|---|---|---|---|---|
| 1 | Lundi | 08:00 | 09:30 | a_2 | cal | M1 | TD | GROUPE1_ISI |
| 2 | Lundi | 09:30 | 11:00 | a_2 | cal | M1 | COUR | ISIS |
| 3 | Dimanche | 08:00 | 09:30 | a_2 | cal | M1 | COUR | ISIS |
| 4 | Lundi | 11:00 | 12:30 | a_2 | cal | M1 | TP | M1_ISIS |
| 5 | Lundi | 13:30 | 15:00 | a_2 | cal | M1 | COUR | f |
| 6 | Lundi | 15:00 | 16:30 | a_2 | cal | M1 | COUR | f |


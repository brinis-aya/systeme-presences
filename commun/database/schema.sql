-- =====================================================================
-- Système de présences : schéma SQLite partagé (Responsable + Enseignant)
-- Fichier cible : data/presences.db
-- Pragmas à appliquer à CHAQUE connexion (voir commun/database/connexion.py) :
--   PRAGMA foreign_keys = ON;  PRAGMA busy_timeout = 5000;
-- Pragma persistant (posé à la création) : PRAGMA journal_mode = WAL;
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------- Référentiels ---------------------------------------------
CREATE TABLE niveau (
    id   INTEGER PRIMARY KEY,                 -- ex-idNiveau
    nom  TEXT NOT NULL UNIQUE                 -- L1, L2, L3, M1, M2, D1..D3 (règle gérée par le service)
);

CREATE TABLE specialite (
    id   INTEGER PRIMARY KEY,                 -- ex-idSpecialite
    nom  TEXT NOT NULL UNIQUE
);

CREATE TABLE matiere (
    id   INTEGER PRIMARY KEY,                 -- ex-idMatiere
    nom  TEXT NOT NULL UNIQUE
);

CREATE TABLE salle (
    id   INTEGER PRIMARY KEY,                 -- ex-idSalle
    nom  TEXT NOT NULL UNIQUE
);

CREATE TABLE type_seance (
    id      INTEGER PRIMARY KEY,
    valeur  TEXT NOT NULL UNIQUE              -- COUR, TD, TP (graphie d'origine conservée)
);

-- ---------- Comptes --------------------------------------------------
CREATE TABLE responsable (
    id             INTEGER PRIMARY KEY,
    username       TEXT NOT NULL UNIQUE,
    mot_de_passe   TEXT NOT NULL,             -- format : pbkdf2_sha256$iter$sel$hash | legacy_sha256$hex
    nom            TEXT,
    prenom         TEXT,
    email          TEXT
);

CREATE TABLE enseignant (
    id             INTEGER PRIMARY KEY,       -- ex-idEnseignant : clé d'identification unique
    nom            TEXT NOT NULL,
    prenom         TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,      -- stocké en minuscules
    username       TEXT NOT NULL UNIQUE,      -- stocké en minuscules
    mot_de_passe   TEXT NOT NULL              -- même format que responsable
);

-- ---------- Étudiants et listes --------------------------------------
CREATE TABLE etudiant (
    id            INTEGER PRIMARY KEY,        -- ex-idEtudiant (ids d'origine conservés)
    matricule     TEXT NOT NULL UNIQUE,       -- TEXT : zéros de tête conservés (ex. 0011537211)
    nom           TEXT NOT NULL,
    prenom        TEXT NOT NULL,
    niveau_id     INTEGER NOT NULL REFERENCES niveau(id)     ON DELETE RESTRICT,
    specialite_id INTEGER NOT NULL REFERENCES specialite(id) ON DELETE RESTRICT
);

CREATE TABLE liste (
    id            INTEGER PRIMARY KEY,        -- ex-idListe
    nom           TEXT NOT NULL UNIQUE,
    niveau_id     INTEGER NOT NULL REFERENCES niveau(id)     ON DELETE RESTRICT,
    specialite_id INTEGER NOT NULL REFERENCES specialite(id) ON DELETE RESTRICT
);

-- Remplace Liste.etudiants (LINKSET). Supprimer un étudiant ou une liste nettoie les liens.
CREATE TABLE liste_etudiant (
    liste_id     INTEGER NOT NULL REFERENCES liste(id)    ON DELETE CASCADE,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    PRIMARY KEY (liste_id, etudiant_id)
) WITHOUT ROWID;

-- ---------- Emploi du temps -------------------------------------------
-- Niveau et spécialité d'une séance se déduisent de sa liste (plus de colonnes redondantes).
CREATE TABLE seance (
    id            INTEGER PRIMARY KEY,        -- ex-idSeance
    jour          TEXT NOT NULL CHECK (jour IN
                    ('Dimanche','Lundi','Mardi','Mercredi','Jeudi','Samedi')),
    heure_debut   TEXT NOT NULL CHECK (heure_debut GLOB '[0-2][0-9]:[0-5][0-9]'),
    heure_fin     TEXT NOT NULL CHECK (heure_fin   GLOB '[0-2][0-9]:[0-5][0-9]'),
    enseignant_id INTEGER NOT NULL REFERENCES enseignant(id)  ON DELETE CASCADE,  -- comportement Java conservé
    matiere_id    INTEGER NOT NULL REFERENCES matiere(id)     ON DELETE RESTRICT,
    salle_id      INTEGER NOT NULL REFERENCES salle(id)       ON DELETE RESTRICT,
    type_id       INTEGER NOT NULL REFERENCES type_seance(id) ON DELETE RESTRICT,
    liste_id      INTEGER NOT NULL REFERENCES liste(id)       ON DELETE RESTRICT,
    CHECK (heure_debut < heure_fin)
);
CREATE INDEX idx_seance_salle_jour ON seance(salle_id, jour, heure_debut);
CREATE INDEX idx_seance_enseignant ON seance(enseignant_id);
CREATE INDEX idx_seance_liste      ON seance(liste_id);
CREATE INDEX idx_seance_matiere    ON seance(matiere_id);

-- ---------- Rapports de présence (écrits par l'app Enseignant) --------
CREATE TABLE rapport (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT UNIQUE,                            -- ex-idRapport (texte)
    nom         TEXT,                                   -- ex-nomRapport
    date_saisie TEXT NOT NULL,                          -- 'YYYY-MM-DD HH:MM:SS'
    statut      TEXT NOT NULL,                          -- SAISI_SEMAINE | AUTO_SAISI_SEMAINE
    seance_id   INTEGER REFERENCES seance(id)  ON DELETE SET NULL,
    matiere_id  INTEGER NOT NULL REFERENCES matiere(id) ON DELETE RESTRICT,
    liste_id    INTEGER NOT NULL REFERENCES liste(id)   ON DELETE RESTRICT
);
CREATE INDEX idx_rapport_matiere_liste ON rapport(matiere_id, liste_id, date_saisie);
CREATE INDEX idx_rapport_date          ON rapport(date_saisie);

-- Remplace Rapport.presences (texte matricule -> statut)
CREATE TABLE presence (
    rapport_id   INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    statut       TEXT NOT NULL CHECK (statut IN ('present','absent')),
    PRIMARY KEY (rapport_id, etudiant_id)
) WITHOUT ROWID;
CREATE INDEX idx_presence_etudiant ON presence(etudiant_id);

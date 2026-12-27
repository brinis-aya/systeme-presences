-- Système de présences : schéma SQLite partagé (Responsable + Enseignant)
-- Fichier cible : data/presences.db
-- Pragmas à appliquer à CHAQUE connexion (voir commun/database/connexion.py) :
--   PRAGMA foreign_keys = ON;  PRAGMA busy_timeout = 5000;
-- Pragma persistant (posé à la création) : PRAGMA journal_mode = WAL;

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
-- statut : present | retard | absent. Les colonnes restent (rapport_id, etudiant_id, statut) :
-- un INSERT positionnel à 3 valeurs continue de fonctionner.
CREATE TABLE presence (
    rapport_id   INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    statut       TEXT NOT NULL CHECK (statut IN ('present','absent','retard')),
    PRIMARY KEY (rapport_id, etudiant_id)
) WITHOUT ROWID;
CREATE INDEX idx_presence_etudiant ON presence(etudiant_id);

-- ==== ADMINISTRATION (idempotent) ====
-- Tout ce qui suit ce marqueur est rejoué par `python -m commun.database.mise_a_jour` sur une base
-- existante : uniquement des CREATE ... IF NOT EXISTS. Les tables d'origine ne sont pas modifiées
-- (aucune colonne ajoutée : les INSERT positionnels existants continuent de fonctionner) ; les
-- informations en plus vivent dans des tables liées 1-1.

-- Type de salle (UC24). Absente pour les salles migrées tant que l'administrateur ne l'a pas renseigné.
CREATE TABLE IF NOT EXISTS salle_type (
    salle_id  INTEGER PRIMARY KEY REFERENCES salle(id) ON DELETE CASCADE,
    type      TEXT NOT NULL CHECK (type IN ('Amphithéâtre','TD','TP'))
);

-- Mot de passe de l'espace étudiant (EF-19, EF-32) ; l'identifiant de connexion est le matricule.
CREATE TABLE IF NOT EXISTS etudiant_compte (
    etudiant_id   INTEGER PRIMARY KEY REFERENCES etudiant(id) ON DELETE CASCADE,
    mot_de_passe  TEXT NOT NULL                -- pbkdf2_sha256
);

-- Comptes supprimés par l'administrateur alors qu'ils ont un historique (UC20 A2) : la ligne d'origine est
-- conservée pour ne pas effacer les présences (presence.etudiant_id est ON DELETE CASCADE).
-- À exclure des listes, des connexions et de l'appel : utiliser les vues etudiant_actif / enseignant_actif.
CREATE TABLE IF NOT EXISTS etudiant_archive (
    etudiant_id  INTEGER PRIMARY KEY REFERENCES etudiant(id) ON DELETE CASCADE,
    archive_le   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS enseignant_archive (
    enseignant_id  INTEGER PRIMARY KEY REFERENCES enseignant(id) ON DELETE CASCADE,
    archive_le     TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS etudiant_actif AS
    SELECT * FROM etudiant WHERE id NOT IN (SELECT etudiant_id FROM etudiant_archive);
CREATE VIEW IF NOT EXISTS enseignant_actif AS
    SELECT * FROM enseignant WHERE id NOT IN (SELECT enseignant_id FROM enseignant_archive);

CREATE TABLE IF NOT EXISTS administrateur (
    id               INTEGER PRIMARY KEY,
    username         TEXT NOT NULL UNIQUE,
    mot_de_passe     TEXT NOT NULL,            -- pbkdf2_sha256 (voir commun/utils/securite.py)
    nom              TEXT,
    prenom           TEXT,
    email            TEXT,
    echecs_connexion INTEGER NOT NULL DEFAULT 0,   -- ES-04 : 5 échecs -> blocage 15 min
    bloque_jusqu_a   TEXT                          -- 'YYYY-MM-DD HH:MM:SS' ou NULL
);

-- Agents de service : badgent au point de contrôle, sans compte sur la plateforme (EF-05, EF-20).
CREATE TABLE IF NOT EXISTS agent (
    id         INTEGER PRIMARY KEY,
    nom        TEXT NOT NULL,
    prenom     TEXT NOT NULL,
    telephone  TEXT,
    fonction   TEXT                            -- ménage, maintenance...
);

-- Points de contrôle IoT : au plus une salle par point, une salle peut en avoir plusieurs (EF-22).
CREATE TABLE IF NOT EXISTS point_controle (
    id           INTEGER PRIMARY KEY,
    identifiant  TEXT NOT NULL UNIQUE,         -- ex. PC-A101-1
    description  TEXT,
    salle_id     INTEGER REFERENCES salle(id) ON DELETE SET NULL,
    actif        INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0, 1)),
    cle_hash     TEXT NOT NULL                 -- SHA-256 de la clé de l'équipement (ES-06), jamais la clé en clair
);
CREATE INDEX IF NOT EXISTS idx_point_controle_salle ON point_controle(salle_id);

-- Badges RFID : exactement un porteur (étudiant, enseignant ou agent). RG-01 : un UID actif = une personne.
CREATE TABLE IF NOT EXISTS badge (
    id                  INTEGER PRIMARY KEY,
    uid                 TEXT NOT NULL,         -- hexadécimal majuscule sans séparateur
    etudiant_id         INTEGER REFERENCES etudiant(id)   ON DELETE CASCADE,
    enseignant_id       INTEGER REFERENCES enseignant(id) ON DELETE CASCADE,
    agent_id            INTEGER REFERENCES agent(id)      ON DELETE CASCADE,
    actif               INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0, 1)),
    associe_le          TEXT NOT NULL,
    desactive_le        TEXT,
    motif_desactivation TEXT,                  -- 'perdu' (UC23), 'compte supprimé'...
    CHECK ((etudiant_id IS NOT NULL) + (enseignant_id IS NOT NULL) + (agent_id IS NOT NULL) = 1)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_badge_uid_actif        ON badge(uid)           WHERE actif = 1;
CREATE UNIQUE INDEX IF NOT EXISTS ux_badge_etudiant_actif   ON badge(etudiant_id)   WHERE actif = 1 AND etudiant_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_badge_enseignant_actif ON badge(enseignant_id) WHERE actif = 1 AND enseignant_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_badge_agent_actif      ON badge(agent_id)      WHERE actif = 1 AND agent_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_badge_uid ON badge(uid);

-- Journal des accès (EF-08, EF-25), écrit par le serveur local. Pas de clé étrangère : le journal
-- survit à la suppression d'une salle, d'un agent ou d'un badge ; les libellés sont copiés au moment de l'accès.
CREATE TABLE IF NOT EXISTS journal_acces (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage         TEXT NOT NULL,          -- 'YYYY-MM-DD HH:MM:SS'
    uid                TEXT NOT NULL,
    type_personne      TEXT CHECK (type_personne IN ('etudiant','enseignant','agent')),   -- NULL : carte inconnue
    personne_id        INTEGER,
    personne           TEXT,                   -- « Prénom Nom » au moment de l'accès
    salle_id           INTEGER,
    salle              TEXT,
    point_controle_id  INTEGER,
    sens               TEXT NOT NULL DEFAULT 'entree' CHECK (sens IN ('entree','sortie')),
    decision           TEXT NOT NULL CHECK (decision IN ('autorise','refuse')),
    motif              TEXT                    -- Carte invalide, Carte désactivée, Cours non programmé, Enseignant non arrivé...
);
CREATE INDEX IF NOT EXISTS idx_journal_acces_date  ON journal_acces(horodatage);
CREATE INDEX IF NOT EXISTS idx_journal_acces_salle ON journal_acces(salle_id, horodatage);

-- Historique des corrections de présence (EF-14, EF-33, UC03), écrit par l'application Enseignant.
CREATE TABLE IF NOT EXISTS historique_correction (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage      TEXT NOT NULL,
    enseignant_id   INTEGER,
    auteur          TEXT NOT NULL,             -- « Prénom Nom » de l'enseignant
    seance_id       INTEGER,
    seance          TEXT,                      -- libellé de la séance (matière, jour, créneau, salle)
    date_seance     TEXT,                      -- 'YYYY-MM-DD'
    etudiant_id     INTEGER,
    etudiant        TEXT,                      -- « matricule – Prénom Nom »
    ancien_statut   TEXT NOT NULL,
    nouveau_statut  TEXT NOT NULL,
    motif           TEXT NOT NULL CHECK (length(trim(motif)) > 0)
);
CREATE INDEX IF NOT EXISTS idx_historique_correction_date ON historique_correction(horodatage);

-- Historique des actions d'administration (EF-33), écrit dans la même transaction que l'action.
CREATE TABLE IF NOT EXISTS historique_action (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage  TEXT NOT NULL,
    role        TEXT NOT NULL,                 -- administrateur, responsable...
    acteur_id   INTEGER,
    acteur      TEXT NOT NULL,                 -- identifiant de connexion
    action      TEXT NOT NULL,                 -- création, modification, suppression, import, connexion...
    objet       TEXT NOT NULL,                 -- salle, badge, étudiant...
    detail      TEXT
);
CREATE INDEX IF NOT EXISTS idx_historique_action_date ON historique_action(horodatage);

-- ES-07 / RG-14 : journal et historiques ni modifiables ni supprimables.
CREATE TRIGGER IF NOT EXISTS journal_acces_sans_modification BEFORE UPDATE ON journal_acces
BEGIN SELECT RAISE(ABORT, 'Le journal des accès ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS journal_acces_sans_suppression BEFORE DELETE ON journal_acces
BEGIN SELECT RAISE(ABORT, 'Le journal des accès ne peut pas être supprimé'); END;
CREATE TRIGGER IF NOT EXISTS historique_correction_sans_modification BEFORE UPDATE ON historique_correction
BEGIN SELECT RAISE(ABORT, 'L''historique des corrections ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS historique_correction_sans_suppression BEFORE DELETE ON historique_correction
BEGIN SELECT RAISE(ABORT, 'L''historique des corrections ne peut pas être supprimé'); END;
CREATE TRIGGER IF NOT EXISTS historique_action_sans_modification BEFORE UPDATE ON historique_action
BEGIN SELECT RAISE(ABORT, 'L''historique des actions ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS historique_action_sans_suppression BEFORE DELETE ON historique_action
BEGIN SELECT RAISE(ABORT, 'L''historique des actions ne peut pas être supprimé'); END;

-- ---------- Serveur local : présences en temps réel (EF-09 à EF-18) ----------
-- Une séance de l'emploi du temps est hebdomadaire ; seance_jour en est l'occurrence datée.
CREATE TABLE IF NOT EXISTS seance_jour (
    seance_id             INTEGER NOT NULL REFERENCES seance(id) ON DELETE CASCADE,
    date_seance           TEXT NOT NULL,       -- 'YYYY-MM-DD'
    enseignant_arrive_le  TEXT,                -- premier badgeage d'entrée de l'enseignant
    etat                  TEXT NOT NULL DEFAULT 'normale' CHECK (etat IN ('normale','enseignant_absent')),
    PRIMARY KEY (seance_id, date_seance)
);

-- Badgeages des étudiants : une ligne par étudiant et par séance datée (RG-06 : pas de doublon).
-- Modifiable : l'enseignant corrige le statut (EF-14), la correction est historisée dans historique_correction.
CREATE TABLE IF NOT EXISTS pointage (
    seance_id    INTEGER NOT NULL,
    date_seance  TEXT NOT NULL,
    etudiant_id  INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    entree       TEXT,                         -- NULL : absent
    sortie       TEXT,
    statut       TEXT NOT NULL CHECK (statut IN ('present','en_retard','absent','sortie_non_badgee')),
    PRIMARY KEY (seance_id, date_seance, etudiant_id),
    FOREIGN KEY (seance_id, date_seance) REFERENCES seance_jour(seance_id, date_seance) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_pointage_etudiant ON pointage(etudiant_id, date_seance);

-- Notifications pour le responsable du département (EF-16, EF-17, EF-18) ; une seule par séance et par type.
CREATE TABLE IF NOT EXISTS notification (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage   TEXT NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('enseignant_absent','pv_absence_collective')),
    seance_id    INTEGER,
    date_seance  TEXT NOT NULL,
    message      TEXT NOT NULL,
    lue          INTEGER NOT NULL DEFAULT 0 CHECK (lue IN (0, 1)),
    UNIQUE (type, seance_id, date_seance)
);

-- PV d'absence collective (EF-17, RG-10). Libellés copiés : le PV reste lisible si la séance change. RG-14 : immuable.
CREATE TABLE IF NOT EXISTS pv_absence (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    horodatage            TEXT NOT NULL,
    seance_id             INTEGER NOT NULL,
    date_seance           TEXT NOT NULL,
    seance                TEXT NOT NULL,       -- « Matière TYPE, Lundi 08:00-09:30 »
    enseignant            TEXT NOT NULL,
    groupe                TEXT NOT NULL,
    salle                 TEXT NOT NULL,
    enseignant_arrive_le  TEXT NOT NULL,
    effectif              INTEGER NOT NULL,    -- étudiants attendus
    UNIQUE (seance_id, date_seance)
);
CREATE TRIGGER IF NOT EXISTS pv_absence_sans_modification BEFORE UPDATE ON pv_absence
BEGIN SELECT RAISE(ABORT, 'Un PV d''absence ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS pv_absence_sans_suppression BEFORE DELETE ON pv_absence
BEGIN SELECT RAISE(ABORT, 'Un PV d''absence ne peut pas être supprimé'); END;

-- Détails facultatifs d'une présence (0 ou 1 ligne par présence) :
-- minutes de retard, heure du badge, origine de la donnée.
CREATE TABLE IF NOT EXISTS presence_detail (
    rapport_id     INTEGER NOT NULL,
    etudiant_id    INTEGER NOT NULL,
    minutes_retard INTEGER CHECK (minutes_retard IS NULL OR minutes_retard > 0),
    heure_badge    TEXT,                                   -- 'YYYY-MM-DD HH:MM:SS'
    source         TEXT NOT NULL DEFAULT 'badge' CHECK (source IN ('badge','manuel')),
    PRIMARY KEY (rapport_id, etudiant_id),
    FOREIGN KEY (rapport_id, etudiant_id) REFERENCES presence(rapport_id, etudiant_id) ON DELETE CASCADE
) WITHOUT ROWID;

-- Traçabilité : une ligne par modification manuelle d'une présence (consultable par le Responsable).
CREATE TABLE IF NOT EXISTS presence_journal (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    rapport_id        INTEGER NOT NULL REFERENCES rapport(id)  ON DELETE CASCADE,
    etudiant_id       INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    enseignant_id     INTEGER REFERENCES enseignant(id) ON DELETE SET NULL,
    ancien_statut     TEXT CHECK (ancien_statut IS NULL OR ancien_statut IN ('present','absent','retard')),
    ancien_minutes    INTEGER,
    nouveau_statut    TEXT NOT NULL CHECK (nouveau_statut IN ('present','absent','retard')),
    nouveau_minutes   INTEGER,
    motif             TEXT,
    date_modification TEXT NOT NULL                        -- 'YYYY-MM-DD HH:MM:SS'
);
CREATE INDEX IF NOT EXISTS idx_journal_rapport
    ON presence_journal(rapport_id, etudiant_id);

CREATE INDEX IF NOT EXISTS idx_journal_enseignant
    ON presence_journal(enseignant_id, date_modification);

-- Seuils de l'application Responsable (écran Paramètres) : une seule ligne. Défauts = version TypeScript de référence.
CREATE TABLE IF NOT EXISTS parametre_seuil (
    id                       INTEGER PRIMARY KEY CHECK (id = 1),
    seuil_retard             INTEGER NOT NULL CHECK (seuil_retard BETWEEN 1 AND 120),
    delai_entree_enseignant  INTEGER NOT NULL CHECK (delai_entree_enseignant BETWEEN 1 AND 120),
    delai_enseignant_absent  INTEGER NOT NULL CHECK (delai_enseignant_absent BETWEEN 1 AND 120),
    delai_salle_vide         INTEGER NOT NULL CHECK (delai_salle_vide BETWEEN 1 AND 120),
    delai_sortie_non_badgee  INTEGER NOT NULL CHECK (delai_sortie_non_badgee BETWEEN 1 AND 120),
    modifie_le               TEXT,
    modifie_par              TEXT
);
INSERT OR IGNORE INTO parametre_seuil(id, seuil_retard, delai_entree_enseignant, delai_enseignant_absent,
                                      delai_salle_vide, delai_sortie_non_badgee)
    VALUES (1, 15, 15, 30, 20, 10);
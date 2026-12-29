-- Schéma SQLite de la base partagée (Administrateur, Responsable, Enseignant, serveur local).
-- Conversion SQLite de « schema (1).sql » (PostgreSQL) : mêmes tables, mêmes colonnes, mêmes contraintes.
--   INT PRIMARY KEY -> INTEGER PRIMARY KEY (numérotation automatique), VARCHAR / DATE / TIME / TIMESTAMP -> TEXT.
-- Formats à respecter partout (SQLite compare des textes) :
--   DATE 'AAAA-MM-JJ' ; TIME 'HH:MM:SS' ; TIMESTAMP 'AAAA-MM-JJ HH:MM:SS'.
PRAGMA foreign_keys = ON;

-- Schéma relationnel : système intelligent de contrôle d'accès et de présence
-- Tous les noms sont en minuscules : écrire les requêtes sans guillemets, ex. SELECT * FROM personne;

--
-- Contraintes NON déclarées ici (à traiter par déclencheur ou par l'application) :
--   RG-11 : pas deux séances sur le même créneau pour une salle ou un enseignant
--   RG-08 : seul l'enseignant de la séance peut corriger une présence
--   RG-14 / ES-07 : journal, corrections et PV non modifiables
--   RG-12 : un étudiant et une séance ont au moins un groupe (liste)
--   ES-04 : blocage après 5 échecs de connexion (logique applicative)
--
-- Règles traitées par l'application :
--   conflit 11 : tous les groupes d'un étudiant ont le même niveau et la même spécialité
--   conflit 6  : un compte supprimé passe à SUPPRIME et son badge est désactivé
--   conflit 10 : un badge n'est réactivable que pour la même personne, si elle n'a aucun autre badge actif
--   conflit 14 : l'e-mail est obligatoire pour les utilisateurs avec compte

CREATE TABLE personne (
    idpersonne  INTEGER PRIMARY KEY,
    nom         TEXT NOT NULL,
    prenom      TEXT NOT NULL,
    email       TEXT UNIQUE,
    telephone   TEXT
);

CREATE TABLE niveau (
    idniveau    INTEGER PRIMARY KEY,
    libelle     TEXT NOT NULL UNIQUE
);

CREATE TABLE specialite (
    idspecialite INTEGER PRIMARY KEY,
    libelle      TEXT NOT NULL UNIQUE
);

CREATE TABLE matiere (
    idmatiere   INTEGER PRIMARY KEY,
    nom         TEXT NOT NULL
);

CREATE TABLE salle (
    idsalle     INTEGER PRIMARY KEY,
    nom         TEXT NOT NULL UNIQUE,
    type        TEXT NOT NULL CHECK (type IN ('AMPHITHEATRE', 'TD', 'TP'))
);

-- utilisateur : sous-type de personne (ceux qui ont un compte)
CREATE TABLE utilisateur (
    idpersonne          INTEGER PRIMARY KEY REFERENCES personne(idpersonne),
    login               TEXT NOT NULL UNIQUE,
    motdepassehash      TEXT NOT NULL,
    statut              TEXT NOT NULL CHECK (statut IN ('ACTIF', 'SUPPRIME')),
    tentativesechouees  INTEGER NOT NULL DEFAULT 0 CHECK (tentativesechouees >= 0),
    dateblocage         TEXT
);

CREATE TABLE etudiant (
    idpersonne  INTEGER PRIMARY KEY REFERENCES utilisateur(idpersonne),
    matricule   TEXT NOT NULL UNIQUE
);

CREATE TABLE enseignant (
    idpersonne  INTEGER PRIMARY KEY REFERENCES utilisateur(idpersonne),
    grade       TEXT
);

CREATE TABLE responsabledepartement (
    idpersonne  INTEGER PRIMARY KEY REFERENCES utilisateur(idpersonne)
);

CREATE TABLE administrateur (
    idpersonne  INTEGER PRIMARY KEY REFERENCES utilisateur(idpersonne)
);

-- agentservice : porteur de badge, sans compte (RG-04, EF-05)
CREATE TABLE agentservice (
    idpersonne  INTEGER PRIMARY KEY REFERENCES personne(idpersonne)
);

-- badge : porté par une personne (étudiant, enseignant ou agent)
CREATE TABLE badge (
    idbadge            INTEGER PRIMARY KEY,
    uid                TEXT NOT NULL UNIQUE,
    dateattribution    TEXT NOT NULL,
    datedesactivation  TEXT,
    statut             TEXT NOT NULL CHECK (statut IN ('ACTIF', 'DESACTIVE')),
    idpersonne         INTEGER NOT NULL REFERENCES personne(idpersonne)
);

CREATE TABLE liste (
    idliste       INTEGER PRIMARY KEY,
    nom           TEXT NOT NULL,
    idniveau      INTEGER NOT NULL REFERENCES niveau(idniveau),
    idspecialite  INTEGER NOT NULL REFERENCES specialite(idspecialite)
);

CREATE TABLE appartenance (
    idetudiant  INTEGER NOT NULL REFERENCES etudiant(idpersonne),
    idliste     INTEGER NOT NULL REFERENCES liste(idliste),
    PRIMARY KEY (idetudiant, idliste)
);

CREATE TABLE pointcontrole (
    idpoint              INTEGER PRIMARY KEY,
    nom                  TEXT NOT NULL,
    localisation         TEXT,
    statut               TEXT NOT NULL CHECK (statut IN ('ACTIF', 'DESACTIVE')),
    cleauthentification  TEXT NOT NULL,
    idsalle              INTEGER REFERENCES salle(idsalle)
);

CREATE TABLE seance (
    idseance                INTEGER PRIMARY KEY,
    date                    TEXT NOT NULL,
    heuredebut              TEXT NOT NULL,
    heurefin                TEXT NOT NULL,
    heurearriveeenseignant  TEXT,
    type                    TEXT NOT NULL CHECK (type IN ('COURS', 'TD', 'TP')),
    etat                    TEXT NOT NULL DEFAULT 'PLANIFIEE'
                            CHECK (etat IN ('PLANIFIEE', 'OUVERTE', 'ENSEIGNANT_ABSENT', 'TERMINEE')),
    idenseignant            INTEGER NOT NULL REFERENCES enseignant(idpersonne),
    idsalle                 INTEGER NOT NULL REFERENCES salle(idsalle),
    idmatiere               INTEGER NOT NULL REFERENCES matiere(idmatiere),
    CHECK (heurefin > heuredebut)
);

CREATE TABLE seanceliste (
    idseance  INTEGER NOT NULL REFERENCES seance(idseance),
    idliste   INTEGER NOT NULL REFERENCES liste(idliste),
    PRIMARY KEY (idseance, idliste)
);

CREATE TABLE presence (
    idpresence      INTEGER PRIMARY KEY,
    heureentree     TEXT,
    heuresortie     TEXT,
    dureeeffective  TEXT,
    statut          TEXT NOT NULL
                    CHECK (statut IN ('PRESENT', 'EN_RETARD', 'ABSENT', 'SORTIE_NON_BADGEE')),
    idetudiant      INTEGER NOT NULL REFERENCES etudiant(idpersonne),
    idseance        INTEGER NOT NULL REFERENCES seance(idseance),
    UNIQUE (idetudiant, idseance)   -- EF-13 : une seule présence par étudiant et par séance
);

CREATE TABLE correction (
    idcorrection   INTEGER PRIMARY KEY,
    dateheure      TEXT NOT NULL,
    ancienstatut   TEXT NOT NULL
                   CHECK (ancienstatut IN ('PRESENT', 'EN_RETARD', 'ABSENT', 'SORTIE_NON_BADGEE')),
    nouveaustatut  TEXT NOT NULL
                   CHECK (nouveaustatut IN ('PRESENT', 'EN_RETARD', 'ABSENT', 'SORTIE_NON_BADGEE')),
    motif          TEXT NOT NULL,           -- obligatoire (RG-08)
    idpresence     INTEGER NOT NULL REFERENCES presence(idpresence),
    idenseignant   INTEGER NOT NULL REFERENCES enseignant(idpersonne),
    -- minutes de retard saisies par l'enseignant (ajout au schéma d'origine, vide si le statut n'est pas EN_RETARD)
    ancienminutes  INTEGER CHECK (ancienminutes >= 0),
    nouveauminutes INTEGER CHECK (nouveauminutes >= 0)
);

-- tentativeacces : toute tentative, y compris carte inconnue (idbadge vide) ou cours non programmé (idseance vide)
CREATE TABLE tentativeacces (
    idacces    INTEGER PRIMARY KEY,
    uid        TEXT NOT NULL,
    dateheure  TEXT NOT NULL,
    decision   TEXT NOT NULL CHECK (decision IN ('AUTORISE', 'REFUSE')),
    motif      TEXT CHECK (motif IN ('CARTE_INVALIDE', 'CARTE_DESACTIVEE',
                                            'COURS_NON_PROGRAMME', 'ENSEIGNANT_NON_ARRIVE',
                                            'RETARD_DEPASSE')),
    idbadge    INTEGER REFERENCES badge(idbadge),
    idsalle    INTEGER NOT NULL REFERENCES salle(idsalle),
    idpoint    INTEGER NOT NULL REFERENCES pointcontrole(idpoint),
    idseance   INTEGER REFERENCES seance(idseance),
    CHECK ((decision = 'REFUSE' AND motif IS NOT NULL)
        OR (decision = 'AUTORISE' AND motif IS NULL))
);

CREATE TABLE procesverbal (
    idpv           INTEGER PRIMARY KEY,
    datecreation   TEXT NOT NULL,
    description    TEXT,
    type           TEXT,
    idseance       INTEGER NOT NULL UNIQUE REFERENCES seance(idseance),   -- 0..1 PV par séance
    idresponsable  INTEGER NOT NULL REFERENCES responsabledepartement(idpersonne)
);

CREATE TABLE notification (
    idnotification  INTEGER PRIMARY KEY,
    contenu         TEXT NOT NULL,
    dateenvoi       TEXT NOT NULL,
    type            TEXT,
    statut          TEXT CHECK (statut IN ('NON_TRAITEE', 'TRAITEE')),
    idseance        INTEGER NOT NULL REFERENCES seance(idseance),
    idresponsable   INTEGER NOT NULL REFERENCES responsabledepartement(idpersonne)
);

-- Seuils (en minutes pour les délais)
CREATE TABLE seuil (
    idseuil                INTEGER PRIMARY KEY,
    retard                 INTEGER NOT NULL,
    absenceenseignant      INTEGER NOT NULL,
    sallesansetudiant      INTEGER NOT NULL,
    sortienonbadgee        INTEGER NOT NULL,
    delaientreeenseignant  INTEGER NOT NULL DEFAULT 15 CHECK (delaientreeenseignant >= 0),
    idresponsable          INTEGER NOT NULL UNIQUE REFERENCES responsabledepartement(idpersonne)
);

CREATE TABLE historiqueaction (
    idaction       INTEGER PRIMARY KEY,
    dateheure      TEXT NOT NULL,
    action         TEXT NOT NULL,
    detail         TEXT,
    idutilisateur  INTEGER NOT NULL REFERENCES utilisateur(idpersonne)
);

-- Vue pour l'espace étudiant : niveau et spécialité de chaque étudiant (conflit 11)
CREATE VIEW vueetudiant AS
SELECT a.idetudiant, n.libelle AS niveau, s.libelle AS specialite
FROM appartenance a
JOIN liste l ON l.idliste = a.idliste
JOIN niveau n ON n.idniveau = l.idniveau
JOIN specialite s ON s.idspecialite = l.idspecialite;


-- ==== COMPLEMENTS (idempotent) ====
-- Règles que l'en-tête laisse aux déclencheurs. Rejoué par
-- `python -m commun.database.mise_a_jour` : uniquement des CREATE ... IF NOT EXISTS.

-- RG-01 / conflit 10 : une personne a au plus un badge actif
CREATE UNIQUE INDEX IF NOT EXISTS ux_badge_actif_par_personne ON badge(idpersonne) WHERE statut = 'ACTIF';

CREATE INDEX IF NOT EXISTS idx_appartenance_liste   ON appartenance(idliste);
CREATE INDEX IF NOT EXISTS idx_seance_date_salle    ON seance(date, idsalle);
CREATE INDEX IF NOT EXISTS idx_seance_enseignant    ON seance(idenseignant, date);
CREATE INDEX IF NOT EXISTS idx_seance_salle         ON seance(idsalle);
CREATE INDEX IF NOT EXISTS idx_seanceliste_liste    ON seanceliste(idliste);
CREATE INDEX IF NOT EXISTS idx_presence_seance      ON presence(idseance);
CREATE INDEX IF NOT EXISTS idx_correction_presence  ON correction(idpresence);
CREATE INDEX IF NOT EXISTS idx_tentativeacces_date  ON tentativeacces(dateheure);
CREATE INDEX IF NOT EXISTS idx_tentativeacces_salle ON tentativeacces(idsalle);
CREATE INDEX IF NOT EXISTS idx_tentativeacces_point ON tentativeacces(idpoint);
CREATE INDEX IF NOT EXISTS idx_historiqueaction_date ON historiqueaction(dateheure);

-- RG-14 / ES-07 : journal, corrections, PV et historique ni modifiables ni supprimables
CREATE TRIGGER IF NOT EXISTS tentativeacces_sans_modification BEFORE UPDATE ON tentativeacces
BEGIN SELECT RAISE(ABORT, 'Le journal des accès ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS tentativeacces_sans_suppression BEFORE DELETE ON tentativeacces
BEGIN SELECT RAISE(ABORT, 'Le journal des accès ne peut pas être supprimé'); END;
CREATE TRIGGER IF NOT EXISTS correction_sans_modification BEFORE UPDATE ON correction
BEGIN SELECT RAISE(ABORT, 'L''historique des corrections ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS correction_sans_suppression BEFORE DELETE ON correction
BEGIN SELECT RAISE(ABORT, 'L''historique des corrections ne peut pas être supprimé'); END;
CREATE TRIGGER IF NOT EXISTS procesverbal_sans_modification BEFORE UPDATE ON procesverbal
BEGIN SELECT RAISE(ABORT, 'Un procès-verbal ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS procesverbal_sans_suppression BEFORE DELETE ON procesverbal
BEGIN SELECT RAISE(ABORT, 'Un procès-verbal ne peut pas être supprimé'); END;
CREATE TRIGGER IF NOT EXISTS historiqueaction_sans_modification BEFORE UPDATE ON historiqueaction
BEGIN SELECT RAISE(ABORT, 'L''historique des actions ne peut pas être modifié'); END;
CREATE TRIGGER IF NOT EXISTS historiqueaction_sans_suppression BEFORE DELETE ON historiqueaction
BEGIN SELECT RAISE(ABORT, 'L''historique des actions ne peut pas être supprimé'); END;

-- Semaine type du responsable (sans dates) ; les séances datées de `seance` en sont générées.
CREATE TABLE IF NOT EXISTS planning (
    idplanning    INTEGER PRIMARY KEY,
    jour          TEXT NOT NULL CHECK (jour IN ('Dimanche','Lundi','Mardi','Mercredi','Jeudi','Samedi')),
    heuredebut    TEXT NOT NULL,
    heurefin      TEXT NOT NULL,
    type          TEXT NOT NULL CHECK (type IN ('COURS','TD','TP')),
    idenseignant  INTEGER NOT NULL REFERENCES enseignant(idpersonne),
    idmatiere     INTEGER NOT NULL REFERENCES matiere(idmatiere),
    idsalle       INTEGER NOT NULL REFERENCES salle(idsalle),
    idliste       INTEGER NOT NULL REFERENCES liste(idliste),
    CHECK (heuredebut < heurefin)
);
CREATE TABLE IF NOT EXISTS seanceplanning (
    idseance    INTEGER PRIMARY KEY REFERENCES seance(idseance) ON DELETE CASCADE,
    idplanning  INTEGER NOT NULL REFERENCES planning(idplanning) ON DELETE CASCADE,
    semaine     TEXT NOT NULL,          -- dimanche de la semaine générée
    UNIQUE (idplanning, semaine)
);

"""Import d'un export OrientDB propre (voir lecture_export) vers une base SQLite à l'ancien format (schema_v1.sql).
La convertir ensuite au schéma courant : python -m commun.database.mise_a_jour

Principes :
 - une seule transaction : tout ou rien ;
 - identifiants d'origine conservés (idEtudiant, idListe, ...) ;
 - seules les normalisations de format indispensables sont appliquées, et chacune est journalisée ;
 - une donnée qui ne peut pas être importée n'est JAMAIS supprimée en silence : elle est signalée
   dans le journal (gravité ERREUR) avec la raison.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from commun.database.connexion import connecter, est_ancien_format
from commun.database.init_db import creer_base
from commun.database.migration.journal import Journal
from commun.utils.securite import (
    encapsuler_sha256_herite, est_sha256_herite, hacher_mot_de_passe,
)

SCHEMA_V1 = Path(__file__).with_name("schema_v1.sql")
JOURS = {j.lower(): j for j in ("Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Samedi")}
RE_HEURE = re.compile(r"^(\d{1,2}):(\d{2})$")
TABLES = ["type_seance", "niveau", "specialite", "matiere", "salle", "responsable", "enseignant",
          "etudiant", "liste", "liste_etudiant", "seance", "rapport", "presence"]
CLASSE_VERS_TABLE = {"Type": "type_seance", "Niveau": "niveau", "Specialite": "specialite",
                     "Matiere": "matiere", "Salle": "salle", "Responsable": "responsable",
                     "ProfilEnseignant": "enseignant", "Etudiant": "etudiant", "Liste": "liste",
                     "Seance": "seance"}


def _tbd(base: sqlite3.Connection) -> bool:
    return all(base.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == 0 for t in TABLES)


class Importeur:
    def __init__(self, cx: sqlite3.Connection, classes: dict[str, list[dict]], journal: Journal):
        self.cx, self.c, self.j = cx, classes, journal
        self.rid: dict[str, tuple[str, int]] = {}   # @rid -> (classe, id SQLite)

    # ---------- outils ------------------------------------------------------
    def _inserer(self, table, id_, rid, sql, params) -> bool:
        self.cx.execute("SAVEPOINT ligne")
        try:
            self.cx.execute(sql, params)
        except sqlite3.IntegrityError as e:
            self.cx.execute("ROLLBACK TO ligne")
            self.cx.execute("RELEASE ligne")
            self.j.anomalie("ERREUR", f"{table} {rid} (id {id_})", f"non importé : {e}")
            return False
        self.cx.execute("RELEASE ligne")
        self.j.importes[table] = self.j.importes.get(table, 0) + 1
        return True

    def _lien(self, rec, champ, classe_attendue, objet, *, obligatoire=True):
        valeur = rec.get(champ)
        if valeur in (None, ""):
            if obligatoire:
                self.j.anomalie("ERREUR", objet, f"lien « {champ} » absent")
            return None
        cible = self.rid.get(valeur)
        if cible is None or cible[0] != classe_attendue:
            self.j.anomalie("ERREUR", objet, f"lien « {champ} » = {valeur} ne désigne aucun enregistrement {classe_attendue} importé")
            return None
        return cible[1]

    def _requis(self, rec, champs, objet) -> bool:
        manquants = [c for c in champs if rec.get(c) in (None, "")]
        if manquants:
            self.j.anomalie("ERREUR", objet, f"champs obligatoires absents : {', '.join(manquants)}")
        return not manquants

    # ---------- référentiels ------------------------------------------------
    def _referentiel(self, classe, table, champ_id, champ_nom):
        for r in self.c.get(classe, []):
            objet = f"{table} {r['@rid']}"
            if not self._requis(r, [champ_id, champ_nom], objet):
                continue
            if self._inserer(table, r[champ_id], r["@rid"], f"INSERT INTO {table}(id,nom) VALUES (?,?)", (r[champ_id], r[champ_nom])):
                self.rid[r["@rid"]] = (classe, r[champ_id])

    def types(self):
        for i, r in enumerate(self.c.get("Type", []), start=1):   # ordre des @rid : TP, TD, COUR
            if self._requis(r, ["valeur"], f"type_seance {r['@rid']}"):
                if self._inserer("type_seance", i, r["@rid"], "INSERT INTO type_seance(id,valeur) VALUES (?,?)", (i, r["valeur"])):
                    self.rid[r["@rid"]] = ("Type", i)
                    self.j.normaliser("type_seance", i, "id", None, i, f"le type « {r['valeur']} » n'avait pas d'identifiant numérique ; attribué dans l'ordre des @rid")

    # ---------- comptes -------------------------------------------------------
    def _mot_de_passe(self, valeur, objet):
        if est_sha256_herite(valeur):
            self.j.normaliser(objet[0], objet[1], "mot_de_passe", "SHA-256 sans sel", "legacy_sha256$… (converti à la 1re connexion)", "hachage hérité conservé, jamais en clair")
            return encapsuler_sha256_herite(valeur)
        self.j.normaliser(objet[0], objet[1], "mot_de_passe", "texte en clair", "pbkdf2_sha256$… (avec sel)", "sécurisation validée")
        return hacher_mot_de_passe(valeur)

    def responsables(self):
        for i, r in enumerate(self.c.get("Responsable", []), start=1):
            objet = f"responsable {r['@rid']}"
            if not self._requis(r, ["username", "password"], objet):
                continue
            id_ = r.get("idResponsable")
            if id_ is None:
                id_ = i
                self.j.normaliser("responsable", id_, "id", None, id_, "aucun idResponsable dans la source ; attribué dans l'ordre des @rid")
            mdp = self._mot_de_passe(r["password"], ("responsable", id_))
            if self._inserer("responsable", id_, r["@rid"],
                             "INSERT INTO responsable(id,username,mot_de_passe,nom,prenom,email) VALUES (?,?,?,?,?,?)",
                             (id_, r["username"], mdp, r.get("nom"), r.get("prenom"), r.get("email"))):
                self.rid[r["@rid"]] = ("Responsable", id_)
            for champ in ("enseignants", "etudiants", "listes", "seances"):
                if r.get(champ):
                    self.j.anomalie("AVERTISSEMENT", objet, f"liste « {champ} » non vide non reprise (relation redondante avec les tables)")

    def enseignants(self):
        for r in self.c.get("ProfilEnseignant", []):
            objet = f"enseignant {r['@rid']}"
            if not self._requis(r, ["idEnseignant", "nom", "prenom", "email", "username", "password"], objet):
                continue
            id_ = r["idEnseignant"]
            email, user = r["email"], r["username"]
            for champ, val in (("email", email), ("username", user)):
                if val != val.lower():
                    self.j.normaliser("enseignant", id_, champ, val, val.lower(), "règle Java : stocké en minuscules")
            mdp = self._mot_de_passe(r["password"], ("enseignant", id_))
            if self._inserer("enseignant", id_, r["@rid"],
                             "INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES (?,?,?,?,?,?)",
                             (id_, r["nom"], r["prenom"], email.lower(), user.lower(), mdp)):
                self.rid[r["@rid"]] = ("ProfilEnseignant", id_)

    # ---------- étudiants et listes ------------------------------------------------
    def etudiants(self):
        for r in self.c.get("Etudiant", []):
            objet = f"etudiant {r['@rid']}"
            if not self._requis(r, ["idEtudiant", "matricule", "nom", "prenom"], objet):
                continue
            niveau = self._lien(r, "niveau", "Niveau", objet)
            spec = self._lien(r, "specialite", "Specialite", objet)
            if niveau is None or spec is None:
                continue
            matricule = r["matricule"]
            if not isinstance(matricule, str):
                self.j.normaliser("etudiant", r["idEtudiant"], "matricule", matricule, str(matricule), "converti en texte")
                matricule = str(matricule)
            for champ in r:
                if champ not in {"@rid", "@class", "idEtudiant", "matricule", "nom", "prenom", "niveau", "specialite"}:
                    self.j.ignorer("Etudiant", r["@rid"], champ, r[champ], "champ absent du schéma Java déclaré ; valeur conservée dans l'export JSON")
            if self._inserer("etudiant", r["idEtudiant"], r["@rid"],
                             "INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES (?,?,?,?,?,?)",
                             (r["idEtudiant"], matricule, r["nom"], r["prenom"], niveau, spec)):
                self.rid[r["@rid"]] = ("Etudiant", r["idEtudiant"])

    def listes(self):
        for r in self.c.get("Liste", []):
            objet = f"liste {r['@rid']}"
            if not self._requis(r, ["idListe", "nomListe"], objet):
                continue
            niveau = self._lien(r, "niveau", "Niveau", objet)
            spec = self._lien(r, "specialite", "Specialite", objet)
            if niveau is None or spec is None:
                continue
            if self._inserer("liste", r["idListe"], r["@rid"],
                             "INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (?,?,?,?)",
                             (r["idListe"], r["nomListe"], niveau, spec)):
                self.rid[r["@rid"]] = ("Liste", r["idListe"])
                for e in r.get("etudiants") or []:
                    cible = self.rid.get(e)
                    if cible is None or cible[0] != "Etudiant":
                        self.j.anomalie("ERREUR", f"liste {r['@rid']} « {r['nomListe']} »", f"membre {e} introuvable : lien liste→étudiant non importé")
                    else:
                        self._inserer("liste_etudiant", f"{r['idListe']}/{cible[1]}", r["@rid"],
                                      "INSERT INTO liste_etudiant(liste_id,etudiant_id) VALUES (?,?)", (r["idListe"], cible[1]))

    # ---------- séances ---------------------------------------------------------------
    def seances(self):
        for r in self.c.get("Seance", []):
            objet = f"seance {r['@rid']}"
            if not self._requis(r, ["idSeance", "jour", "heureDebut", "heureFin"], objet):
                continue
            id_ = r["idSeance"]
            jour = JOURS.get(str(r["jour"]).strip().lower())
            if jour is None:
                self.j.anomalie("ERREUR", objet, f"jour « {r['jour']} » inconnu : séance non importée")
                continue
            if jour != r["jour"]:
                self.j.normaliser("seance", id_, "jour", r["jour"], jour, "majuscule initiale (valeurs autorisées : Dimanche…Samedi)")
            heures = []
            for champ in ("heureDebut", "heureFin"):
                m = RE_HEURE.match(str(r[champ]).strip())
                if not m:
                    self.j.anomalie("ERREUR", objet, f"{champ} « {r[champ]} » illisible : séance non importée")
                    break
                h = f"{int(m.group(1)):02d}:{m.group(2)}"
                if h != r[champ]:
                    self.j.normaliser("seance", id_, "heure_debut" if champ == "heureDebut" else "heure_fin", r[champ], h, "format HH:MM sur 2 chiffres (le tri texte classait mal 8:00 / 10:00)")
                heures.append(h)
            if len(heures) != 2:
                continue
            type_champ = "tSeance" if "tSeance" in r else "tseance"
            ens = self._lien(r, "enseignant", "ProfilEnseignant", objet)
            mat = self._lien(r, "matiere", "Matiere", objet)
            sal = self._lien(r, "salle", "Salle", objet)
            typ = self._lien(r, type_champ, "Type", objet)
            lis = self._lien(r, "liste", "Liste", objet)
            if None in (ens, mat, sal, typ, lis):
                continue
            if r.get("presences"):
                self.j.anomalie("AVERTISSEMENT", objet, f"champ « presences » non vide ({r['presences']}) : non repris")
            for champ in ("niveau", "specialite"):
                if r.get(champ):
                    self.j.ignorer("Seance", r["@rid"], champ, r[champ], "déduit de la liste dans le nouveau schéma")
            self._inserer("seance", id_, r["@rid"],
                          "INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id) VALUES (?,?,?,?,?,?,?,?,?)",
                          (id_, jour, heures[0], heures[1], ens, mat, sal, typ, lis))

    def non_geres(self):
        for classe, recs in self.c.items():
            if classe not in CLASSE_VERS_TABLE and recs:
                self.j.anomalie("ERREUR", f"classe {classe}", f"{len(recs)} enregistrement(s) non importé(s) : classe non prise en charge par cet import")


def importer(export_json: str | Path, chemin_base: str | Path | None = None, *, force: bool = False) -> Journal:
    donnees = json.loads(Path(export_json).read_text(encoding="utf-8"))
    classes = donnees["classes"]
    journal = Journal(source={k: len(v) for k, v in classes.items()})

    cx = connecter(chemin_base)
    if not est_ancien_format(cx) or not _tbd(cx):
        cx.close()
        if not force:
            raise RuntimeError("La base n'est pas une base vide à l'ancien format : import refusé (--force la recrée et EFFACE son contenu).")
        creer_base(chemin_base, force=True, schema=SCHEMA_V1)
        cx = connecter(chemin_base)
    cx.isolation_level = None     # transaction gérée explicitement
    imp = Importeur(cx, classes, journal)
    cx.execute("BEGIN")
    try:
        imp.types()
        for classe, table, cid, cnom in (("Niveau", "niveau", "idNiveau", "nomNiveau"), ("Specialite", "specialite", "idSpecialite", "nomSpecialite"),
                                         ("Matiere", "matiere", "idMatiere", "nomMatiere"), ("Salle", "salle", "idSalle", "nomSalle")):
            imp._referentiel(classe, table, cid, cnom)
        imp.responsables(); imp.enseignants(); imp.etudiants(); imp.listes(); imp.seances(); imp.non_geres()
        cx.execute("COMMIT")
    except BaseException:
        cx.execute("ROLLBACK")
        raise
    finally:
        cx.close()
    return journal

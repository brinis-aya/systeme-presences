"""Vérifications indépendantes de l'import : on relit SQLite et on compare à l'export source."""
from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from commun.database.connexion import connecter
from commun.database.migration.importer import CLASSE_VERS_TABLE, JOURS, RE_HEURE
from commun.utils.securite import verifier_mot_de_passe


def _heure(h):
    m = RE_HEURE.match(str(h).strip())
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def _controle(nom, ok, detail=""):
    return {"nom": nom, "ok": bool(ok), "detail": detail}


def chevauche(a, b):
    """Règle corrigée : deux séances se chevauchent si elles partagent un intervalle de temps non vide."""
    return a["heure_debut"] < b["heure_fin"] and a["heure_fin"] > b["heure_debut"]


def chevauche_ancienne_regle(a, b):
    """Règle Java d'origine (bornes incluses) : sert uniquement à documenter le faux positif."""
    return a["heure_debut"] <= b["heure_fin"] and a["heure_fin"] >= b["heure_debut"]


def verifier(export_json, chemin_base=None, *, journal=None) -> dict:
    donnees = json.loads(Path(export_json).read_text(encoding="utf-8"))
    src = donnees["classes"]
    nom_de = {r["@rid"]: r for recs in src.values() for r in recs}

    def ref(rid, champ):
        """Valeur d'un champ de l'enregistrement lié ; un lien cassé devient une valeur explicite (jamais une exception)."""
        return nom_de[rid][champ] if rid in nom_de else f"<lien cassé {rid}>"
    cx = connecter(chemin_base)
    cx.row_factory = sqlite3.Row
    res = {"controles": [], "effectifs": [], "differences": [], "info": {}}
    C = res["controles"]

    # 1. intégrité structurelle -------------------------------------------------
    C.append(_controle("PRAGMA integrity_check", cx.execute("PRAGMA integrity_check").fetchone()[0] == "ok"))
    fk = cx.execute("PRAGMA foreign_key_check").fetchall()
    C.append(_controle("PRAGMA foreign_key_check (clés étrangères)", not fk, f"{len(fk)} violation(s)"))

    # 2. effectifs --------------------------------------------------------------------
    sqlite_n = lambda t: cx.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    attendus = {t: len(src.get(c, [])) for c, t in CLASSE_VERS_TABLE.items()}
    attendus["liste_etudiant"] = sum(len(r.get("etudiants") or []) for r in src.get("Liste", []))
    attendus["rapport"] = len(src.get("Rapport", []))
    attendus["presence"] = 0
    meta = donnees.get("meta", {}).get("effectifs_console_orientdb", {})
    inverse = {t: c for c, t in CLASSE_VERS_TABLE.items()}
    inverse.update({"rapport": "Rapport"})
    for t, attendu in attendus.items():
        n = sqlite_n(t)
        res["effectifs"].append({"table": t, "orientdb": meta.get(inverse.get(t)), "source_json": attendu, "sqlite": n, "ok": n == attendu})
    C.append(_controle("Effectifs : SQLite = export source pour chaque table", all(e["ok"] for e in res["effectifs"])))
    C.append(_controle("Effectifs : export JSON = console OrientDB pour chaque classe",
                       all(len(src.get(c, [])) == n for c, n in meta.items()), f"{len(meta)} classes comparées"))

    # 3. fidélité champ par champ (jointures par NOMS, indépendantes de l'import) -----------
    diffs = res["differences"]

    def cmp(table, id_, champ, attendu, obtenu):
        if attendu != obtenu:
            diffs.append(dict(table=table, id=id_, champ=champ, attendu=attendu, obtenu=obtenu))

    for classe, table, cid, cnom in (("Niveau", "niveau", "idNiveau", "nomNiveau"), ("Specialite", "specialite", "idSpecialite", "nomSpecialite"),
                                     ("Matiere", "matiere", "idMatiere", "nomMatiere"), ("Salle", "salle", "idSalle", "nomSalle")):
        for r in src.get(classe, []):
            ligne = cx.execute(f"SELECT nom FROM {table} WHERE id=?", (r[cid],)).fetchone()
            cmp(table, r[cid], "nom", r[cnom], ligne["nom"] if ligne else None)
    for i, r in enumerate(src.get("Type", []), 1):
        ligne = cx.execute("SELECT valeur FROM type_seance WHERE id=?", (i,)).fetchone()
        cmp("type_seance", i, "valeur", r["valeur"], ligne["valeur"] if ligne else None)
    for r in src.get("ProfilEnseignant", []):
        l = cx.execute("SELECT * FROM enseignant WHERE id=?", (r["idEnseignant"],)).fetchone()
        for champ, f in (("nom", str), ("prenom", str), ("email", str.lower), ("username", str.lower)):
            cmp("enseignant", r["idEnseignant"], champ, f(r[champ]), l[champ] if l else None)
        stocke = l["mot_de_passe"] if l else ""
        ok_mdp = stocke == f"legacy_sha256${r['password']}" if re.fullmatch(r"[0-9a-f]{64}", r["password"]) else verifier_mot_de_passe(r["password"], stocke)
        cmp("enseignant", r["idEnseignant"], "mot de passe (équivalent)", True, ok_mdp)
    for i, r in enumerate(src.get("Responsable", []), 1):
        id_ = r.get("idResponsable", i)
        l = cx.execute("SELECT * FROM responsable WHERE id=?", (id_,)).fetchone()
        cmp("responsable", id_, "username", r["username"], l["username"] if l else None)
        cmp("responsable", id_, "mot de passe (équivalent)", True, bool(l) and verifier_mot_de_passe(r["password"], l["mot_de_passe"]))
    for r in src.get("Etudiant", []):
        l = cx.execute("""SELECT e.*, n.nom AS niv, s.nom AS spe FROM etudiant e
                          JOIN niveau n ON n.id=e.niveau_id JOIN specialite s ON s.id=e.specialite_id WHERE e.id=?""", (r["idEtudiant"],)).fetchone()
        att = dict(matricule=r["matricule"], nom=r["nom"], prenom=r["prenom"], niv=ref(r["niveau"], "nomNiveau"), spe=ref(r["specialite"], "nomSpecialite"))
        for champ, v in att.items():
            cmp("etudiant", r["idEtudiant"], champ, v, l[champ] if l else None)
    for r in src.get("Liste", []):
        l = cx.execute("""SELECT l.*, n.nom AS niv, s.nom AS spe FROM liste l JOIN niveau n ON n.id=l.niveau_id
                          JOIN specialite s ON s.id=l.specialite_id WHERE l.id=?""", (r["idListe"],)).fetchone()
        att = dict(nom=r["nomListe"], niv=ref(r["niveau"], "nomNiveau"), spe=ref(r["specialite"], "nomSpecialite"))
        for champ, v in att.items():
            cmp("liste", r["idListe"], champ, v, l[champ] if l else None)
        membres = {ref(e, "matricule") for e in r.get("etudiants") or []}
        obtenus = {x[0] for x in cx.execute("SELECT e.matricule FROM liste_etudiant le JOIN etudiant e ON e.id=le.etudiant_id WHERE le.liste_id=?", (r["idListe"],))}
        cmp("liste", r["idListe"], "membres (matricules)", sorted(membres), sorted(obtenus))
    for r in src.get("Seance", []):
        l = cx.execute("""SELECT s.*, e.username AS ens, m.nom AS mat, sa.nom AS sal, t.valeur AS typ, li.nom AS lis
                          FROM seance s JOIN enseignant e ON e.id=s.enseignant_id JOIN matiere m ON m.id=s.matiere_id
                          JOIN salle sa ON sa.id=s.salle_id JOIN type_seance t ON t.id=s.type_id JOIN liste li ON li.id=s.liste_id
                          WHERE s.id=?""", (r["idSeance"],)).fetchone()
        tcle = "tSeance" if "tSeance" in r else "tseance"
        att = dict(jour=JOURS[r["jour"].strip().lower()], heure_debut=_heure(r["heureDebut"]), heure_fin=_heure(r["heureFin"]),
                   ens=ref(r["enseignant"], "username").lower(), mat=ref(r["matiere"], "nomMatiere"), sal=ref(r["salle"], "nomSalle"),
                   typ=ref(r[tcle], "valeur"), lis=ref(r["liste"], "nomListe"))
        for champ, v in att.items():
            cmp("seance", r["idSeance"], champ, v, l[champ] if l else None)
    C.append(_controle("Fidélité : chaque champ relu dans SQLite = source (après normalisations)", not diffs, f"{len(diffs)} différence(s)"))

    # 4. doublons -------------------------------------------------------------------------------
    doublons = []
    for table, col in (("niveau", "nom"), ("specialite", "nom"), ("matiere", "nom"), ("salle", "nom"), ("liste", "nom"),
                       ("etudiant", "matricule"), ("enseignant", "email"), ("enseignant", "username"), ("responsable", "username")):
        vus = defaultdict(list)
        for l in cx.execute(f"SELECT id, {col} AS v FROM {table}"):
            vus[re.sub(r"\s+", " ", str(l["v"]).strip()).casefold()].append(l["id"])
        doublons += [f"{table}.{col} : ids {ids} identiques (casse/espaces ignorés)" for ids in vus.values() if len(ids) > 1]
    C.append(_controle("Doublons (hors casse et espaces) dans les colonnes uniques", not doublons, "; ".join(doublons) or "aucun"))
    for table, ident in (("etudiant", "nom || ' ' || prenom"), ("enseignant", "nom || ' ' || prenom")):
        vus = defaultdict(list)
        for l in cx.execute(f"SELECT id, {ident} AS v FROM {table}"):
            vus[l["v"].casefold()].append(l["id"])
        res["info"][f"homonymes_{table}"] = [ids for ids in vus.values() if len(ids) > 1]

    # 5. cohérence métier --------------------------------------------------------------------------
    incoh = cx.execute("""SELECT l.nom AS liste, e.nom, e.prenom FROM liste_etudiant le JOIN liste l ON l.id=le.liste_id
                          JOIN etudiant e ON e.id=le.etudiant_id WHERE e.niveau_id<>l.niveau_id OR e.specialite_id<>l.specialite_id""").fetchall()
    C.append(_controle("Étudiants de chaque liste = niveau et spécialité de la liste", not incoh, "; ".join(f"{x['liste']}: {x['nom']} {x['prenom']}" for x in incoh) or "tous cohérents"))
    res["info"]["etudiants_sans_liste"] = [dict(x) for x in cx.execute("SELECT id, matricule, nom, prenom FROM etudiant WHERE id NOT IN (SELECT etudiant_id FROM liste_etudiant)")]
    res["info"]["listes_vides"] = [dict(x) for x in cx.execute("SELECT id, nom FROM liste WHERE id NOT IN (SELECT liste_id FROM liste_etudiant)")]
    res["info"]["referentiels_inutilises"] = {
        "niveau": [x[0] for x in cx.execute("SELECT nom FROM niveau WHERE id NOT IN (SELECT niveau_id FROM etudiant UNION SELECT niveau_id FROM liste)")],
        "specialite": [x[0] for x in cx.execute("SELECT nom FROM specialite WHERE id NOT IN (SELECT specialite_id FROM etudiant UNION SELECT specialite_id FROM liste)")],
        "type_seance": [x[0] for x in cx.execute("SELECT valeur FROM type_seance WHERE id NOT IN (SELECT type_id FROM seance)")],
    }
    res["info"]["listes_sans_seance"] = [x[0] for x in cx.execute("SELECT nom FROM liste WHERE id NOT IN (SELECT liste_id FROM seance)")]

    # 6. conflits sur les séances réellement importées -----------------------------------------------
    seances = [dict(x) for x in cx.execute("""SELECT s.*, sa.nom AS salle, e.username AS ens, li.nom AS liste FROM seance s
                JOIN salle sa ON sa.id=s.salle_id JOIN enseignant e ON e.id=s.enseignant_id JOIN liste li ON li.id=s.liste_id ORDER BY s.id""")]
    def paires(cle):
        out = []
        for i, a in enumerate(seances):
            for b in seances[i + 1:]:
                if a[cle] == b[cle] and a["jour"] == b["jour"]:
                    out.append((a, b))
        return out
    res["conflits"] = {
        "salle_reels": [(a["id"], b["id"], a["salle"], a["jour"]) for a, b in paires("salle_id") if chevauche(a, b)],
        "salle_consecutives": [(a["id"], b["id"], a["salle"], a["jour"], a["heure_fin"]) for a, b in paires("salle_id") if not chevauche(a, b) and chevauche_ancienne_regle(a, b)],
        "enseignant_reels": [(a["id"], b["id"], a["ens"], a["jour"]) for a, b in paires("enseignant_id") if chevauche(a, b)],
        "liste_reels": [(a["id"], b["id"], a["liste"], a["jour"]) for a, b in paires("liste_id") if chevauche(a, b)],
        "salle_ancienne_regle": [(a["id"], b["id"]) for a, b in paires("salle_id") if chevauche_ancienne_regle(a, b)],
    }
    C.append(_controle("Conflits de salle réels (règle corrigée) sur les séances importées", not res["conflits"]["salle_reels"],
                       f"{len(res['conflits']['salle_reels'])} conflit(s) ; {len(res['conflits']['salle_consecutives'])} paire(s) consécutive(s) autorisée(s)"))
    res["seances"] = seances

    # 7. éléments d'apparence test (heuristique, aucune donnée modifiée) --------------------------------
    court = lambda s, n=2: len(str(s).strip()) <= n
    res["apparence_test"] = (
        [f"étudiant {x['id']} « {x['nom']} {x['prenom']} » (matricule {x['matricule']})" for x in cx.execute("SELECT * FROM etudiant") if court(x["nom"]) or court(x["prenom"]) or len(x["matricule"]) < 4]
        + [f"liste {x['id']} « {x['nom']} »" for x in cx.execute("SELECT * FROM liste") if court(x["nom"])]
        + [f"matière {x['id']} « {x['nom']} »" for x in cx.execute("SELECT * FROM matiere") if court(x["nom"], 3)]
        + [f"enseignant {x['id']} « {x['nom']} {x['prenom']} » ({x['email']})" for x in cx.execute("SELECT * FROM enseignant") if court(x["nom"]) or court(x["prenom"])]
    )
    cx.close()
    res["ok"] = all(c["ok"] for c in C) and (journal is None or not journal.erreurs())
    return res

"""Génération du rapport de migration (Markdown, en français). Aucun mot de passe n'y figure."""
from __future__ import annotations

import datetime
import json
import sqlite3
from pathlib import Path

from commun.database.connexion import connecter


def _tableau(entetes, lignes):
    sortie = ["| " + " | ".join(entetes) + " |", "|" + "|".join("---" for _ in entetes) + "|"]
    sortie += ["| " + " | ".join("" if c is None else str(c) for c in l) + " |" for l in lignes]
    return "\n".join(sortie)


def generer(export_json, chemin_base, journal, res, destination) -> Path:
    meta = json.loads(Path(export_json).read_text(encoding="utf-8")).get("meta", {})
    cx = connecter(chemin_base)
    cx.row_factory = sqlite3.Row
    L = []
    ajouter = L.append
    ajouter("# Rapport de migration OrientDB → SQLite\n")
    ajouter(f"- Généré le : {datetime.datetime.now():%Y-%m-%d %H:%M}")
    ajouter(f"- Source : base `Presences` de l'archive `appResponsableVF.rar` (OrientDB {meta.get('orientdb', '?')}, travail sur copie)")
    ajouter(f"- SHA-256 de l'archive d'origine : `{meta.get('sha256_rar', '?')}`")
    ajouter("- Destination : `data/presences.db`")
    ajouter(f"- **Résultat global : {'SUCCÈS — toutes les vérifications passent' if res['ok'] else 'ÉCHEC — voir les contrôles et anomalies ci-dessous'}**\n")

    ajouter("## 1. Effectifs\n")
    ajouter(_tableau(["Table SQLite", "OrientDB (console)", "Export JSON", "SQLite", "État"],
                     [(e["table"], e["orientdb"] if e["orientdb"] is not None else "—", e["source_json"], e["sqlite"], "✔" if e["ok"] else "✘") for e in res["effectifs"]]))
    ajouter("\n`liste_etudiant` remplace le champ `Liste.etudiants` : l'effectif source est le nombre total de liens. `rapport` et `presence` sont vides car la source ne contient aucun rapport.\n")

    ajouter("## 2. Contrôles\n")
    ajouter(_tableau(["Contrôle", "État", "Détail"], [(c["nom"], "✔" if c["ok"] else "✘", c["detail"]) for c in res["controles"]]))
    if res["differences"]:
        ajouter("\n### Différences détectées\n")
        ajouter(_tableau(["Table", "Id", "Champ", "Attendu", "Obtenu"], [(d["table"], d["id"], d["champ"], d["attendu"], d["obtenu"]) for d in res["differences"]]))

    ajouter("\n## 3. Corrections de format effectuées\n")
    if journal.normalisations:
        ajouter(_tableau(["Table", "Id", "Champ", "Avant", "Après", "Raison"],
                         [(n["table"], n["id"], n["champ"], n["avant"], n["apres"], n["raison"]) for n in journal.normalisations]))
    else:
        ajouter("Aucune.")

    ajouter("\n## 4. Champs non repris (valeurs conservées dans `data/exports_orientdb/presences_rar.json`)\n")
    if journal.ignores:
        ajouter(_tableau(["Classe", "@rid", "Champ", "Valeur", "Raison"], [(i["classe"], i["rid"], i["champ"], i["valeur"], i["raison"]) for i in journal.ignores]))
    else:
        ajouter("Aucun.")

    ajouter("\n## 5. Anomalies et points à valider\n")
    if journal.anomalies:
        ajouter(_tableau(["Gravité", "Objet", "Message"], [(a["gravite"], a["objet"], a["message"]) for a in journal.anomalies]))
    else:
        ajouter("Aucune anomalie bloquante : aucun enregistrement rejeté, aucun lien cassé.")
    ajouter("\n**Éléments d'apparence test (heuristique : noms très courts ; conservés tels quels, à valider par vous) :**\n")
    ajouter("\n".join(f"- {x}" for x in res["apparence_test"]) or "- aucun")
    inf = res["info"]
    ajouter("\n**Observations (aucune action effectuée) :**\n")
    ajouter(f"- Étudiants sans liste : {[f'{x['nom']} {x['prenom']} (id {x['id']})' for x in inf['etudiants_sans_liste']] or 'aucun'}")
    ajouter(f"- Listes sans étudiant : {[x['nom'] for x in inf['listes_vides']] or 'aucune'}")
    ajouter(f"- Listes sans séance : {inf['listes_sans_seance'] or 'aucune'}")
    ajouter(f"- Référentiels non utilisés : {inf['referentiels_inutilises']}")
    ajouter(f"- Homonymes (étudiants) : {inf['homonymes_etudiant'] or 'aucun'} ; (enseignants) : {inf['homonymes_enseignant'] or 'aucun'}")

    ajouter("\n## 6. Conflits sur les séances importées\n")
    k = res["conflits"]
    ajouter(f"- Séances analysées : {len(res['seances'])}")
    ajouter(f"- **Conflits de salle réels (règle corrigée : chevauchement strict)** : {k['salle_reels'] or 'aucun'}")
    ajouter(f"- Séances consécutives dans la même salle, autorisées : {len(k['salle_consecutives'])} paire(s) {k['salle_consecutives']}")
    ajouter(f"- Paires que l'ancienne règle Java (bornes incluses) aurait refusées : {len(k['salle_ancienne_regle'])} {k['salle_ancienne_regle']}")
    ajouter(f"- Information (non vérifié par la version Java, aucune règle ajoutée) — chevauchements d'enseignant : {k['enseignant_reels'] or 'aucun'} ; de liste : {k['liste_reels'] or 'aucun'}")

    ajouter("\n## 7. Inventaire des données importées\n")
    for titre, sql, ent in (
        ("Niveaux", "SELECT id, nom FROM niveau ORDER BY id", ["id", "nom"]),
        ("Spécialités", "SELECT id, nom FROM specialite ORDER BY id", ["id", "nom"]),
        ("Matières", "SELECT id, nom FROM matiere ORDER BY id", ["id", "nom"]),
        ("Salles", "SELECT id, nom FROM salle ORDER BY id", ["id", "nom"]),
        ("Types de séance", "SELECT id, valeur FROM type_seance ORDER BY id", ["id", "valeur"]),
        ("Comptes responsables", "SELECT id, username, substr(mot_de_passe,1,13) || '…' AS format_mdp FROM responsable", ["id", "username", "format du mot de passe"]),
        ("Enseignants", "SELECT id, nom, prenom, email, username, substr(mot_de_passe,1,13) || '…' AS f FROM enseignant", ["id", "nom", "prénom", "email", "username", "format du mot de passe"]),
        ("Étudiants", "SELECT e.id, e.matricule, e.nom, e.prenom, n.nom, s.nom FROM etudiant e JOIN niveau n ON n.id=e.niveau_id JOIN specialite s ON s.id=e.specialite_id ORDER BY e.id", ["id", "matricule", "nom", "prénom", "niveau", "spécialité"]),
        ("Listes", "SELECT l.id, l.nom, n.nom, s.nom, (SELECT COUNT(*) FROM liste_etudiant WHERE liste_id=l.id) FROM liste l JOIN niveau n ON n.id=l.niveau_id JOIN specialite s ON s.id=l.specialite_id ORDER BY l.id", ["id", "nom", "niveau", "spécialité", "étudiants"]),
        ("Séances", "SELECT s.id, s.jour, s.heure_debut, s.heure_fin, e.username, m.nom, sa.nom, t.valeur, li.nom FROM seance s JOIN enseignant e ON e.id=s.enseignant_id JOIN matiere m ON m.id=s.matiere_id JOIN salle sa ON sa.id=s.salle_id JOIN type_seance t ON t.id=s.type_id JOIN liste li ON li.id=s.liste_id ORDER BY s.id", ["id", "jour", "début", "fin", "enseignant", "matière", "salle", "type", "liste"]),
    ):
        ajouter(f"### {titre}\n")
        ajouter(_tableau(ent, [tuple(r) for r in cx.execute(sql)]) + "\n")
    cx.close()
    destination = Path(destination)
    destination.write_text("\n".join(L) + "\n", encoding="utf-8")
    return destination

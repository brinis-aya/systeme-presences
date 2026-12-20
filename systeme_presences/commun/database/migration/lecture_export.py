"""Lecture d'un export OrientDB (EXPORT DATABASE ... -> .json.gz) et production d'un JSON propre.

Le format d'export d'OrientDB n'est pas du JSON strict (virgules doublées). On le répare, puis on
extrait tous les enregistrements des classes métier, avec leur @rid et TOUTES leurs propriétés.
"""
from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

CLASSES_SYSTEME = {"_studio"}


def _est_classe_metier(nom: str) -> bool:
    return not nom.startswith("O") and nom not in CLASSES_SYSTEME | {"V", "E"}


def lire_export_brut(chemin: str | Path) -> dict:
    texte = gzip.open(chemin, "rt", encoding="utf-8").read()
    return json.loads(re.sub(r",\s*,+", ",", texte))


def extraire_enregistrements(export: dict) -> dict[str, list[dict]]:
    """{classe: [enregistrement, ...]} dans l'ordre des @rid ; propriétés d'origine intactes."""
    resultat: dict[str, list[dict]] = {}

    def parcourir(noeud):
        if isinstance(noeud, dict):
            classe = noeud.get("@class")
            if classe and "@rid" in noeud and _est_classe_metier(classe):
                brut = {k: v for k, v in noeud.items() if k not in ("@type", "@version", "@fieldTypes")}
                resultat.setdefault(classe, []).append(brut)
            for v in noeud.values():
                parcourir(v)
        elif isinstance(noeud, list):
            for v in noeud:
                parcourir(v)

    parcourir(export)
    for liste in resultat.values():
        liste.sort(key=lambda r: tuple(int(x) for x in r["@rid"].lstrip("#").split(":")))
    return resultat


def classes_declarees(export: dict) -> list[str]:
    return sorted(c["name"] for c in export.get("schema", {}).get("classes", []) if _est_classe_metier(c["name"]))


def lire_comptes_console(chemin_texte: str | Path, classes: list[str]) -> dict[str, int]:
    """Effectifs par classe lus dans la sortie de LIST CLASSES (les noms longs y sont tronqués avec « ... »)."""
    comptes: dict[str, int] = {}
    for ligne in Path(chemin_texte).read_text(encoding="utf-8", errors="replace").splitlines():
        c = [x.strip() for x in ligne.split("|")]
        if len(c) > 5 and c[1].isdigit() and c[2].isdigit():
            nom = c[4]
            candidats = [k for k in classes if k == nom or (nom.endswith("...") and k.startswith(nom[:-3]))]
            if len(candidats) == 1:
                comptes[candidats[0]] = int(c[2])
    return comptes


def ecrire_json_propre(enregistrements: dict, meta: dict, destination: str | Path) -> Path:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps({"meta": meta, "classes": enregistrements}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return destination

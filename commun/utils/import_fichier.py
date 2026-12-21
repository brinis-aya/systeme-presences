"""Lecture d'un fichier CSV ou Excel importé (UC05) en lignes {colonne normalisée: texte}.

Colonnes normalisées : minuscules, sans accents, espaces et tirets remplacés par « _ » (« Heure début » -> heure_debut).
Le CSV accepte « ; » ou « , » comme séparateur, en UTF-8 (avec ou sans BOM) ou en Windows-1252 (Excel français).
"""
from __future__ import annotations

import csv
import io
import unicodedata
from datetime import datetime, time

from openpyxl import load_workbook


class FichierIllisible(ValueError):
    pass


def normaliser(nom: str) -> str:
    sans_accents = unicodedata.normalize("NFKD", str(nom or "")).encode("ascii", "ignore").decode()
    return "_".join(sans_accents.lower().replace("-", " ").replace("'", " ").split())


def _cellule(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if hasattr(v, "strftime") and not hasattr(v, "year"):        # datetime.time (heures saisies dans Excel)
        return v.strftime("%H:%M")
    if isinstance(v, datetime) and v.time() == time():           # date saisie dans Excel, sans heure
        return v.date().isoformat()
    return str(v).strip()


def lire_tableau(nom_fichier: str, contenu: bytes) -> list[dict[str, str]]:
    """Lignes non vides du fichier (la première ligne donne les noms de colonnes)."""
    extension = nom_fichier.lower().rsplit(".", 1)[-1]
    try:
        if extension in ("xlsx", "xlsm"):
            feuille = load_workbook(io.BytesIO(contenu), read_only=True, data_only=True).active
            rangees = [[_cellule(v) for v in r] for r in feuille.iter_rows(values_only=True)]
        elif extension == "csv":
            for encodage in ("utf-8-sig", "cp1252"):
                try:
                    texte = contenu.decode(encodage)
                    break
                except UnicodeDecodeError:
                    continue
            separateur = ";" if texte.split("\n", 1)[0].count(";") >= texte.split("\n", 1)[0].count(",") else ","
            rangees = [[c.strip() for c in r] for r in csv.reader(io.StringIO(texte), delimiter=separateur)]
        else:
            raise FichierIllisible("Format non pris en charge : choisissez un fichier .csv ou .xlsx.")
    except FichierIllisible:
        raise
    except Exception as e:
        raise FichierIllisible(f"Fichier illisible ({e.__class__.__name__}). Vérifiez qu'il s'agit d'un CSV ou d'un Excel valide.") from e
    rangees = [r for r in rangees if any(r)]
    if not rangees:
        raise FichierIllisible("Le fichier est vide.")
    entetes = [normaliser(e) for e in rangees[0]]
    return [{e: (r[i] if i < len(r) else "") for i, e in enumerate(entetes) if e} for r in rangees[1:]]

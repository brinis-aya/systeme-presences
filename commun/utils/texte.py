"""Outils de texte : comparaison tolérante (accents, casse, espaces) pour les imports, lecture d'entiers de formulaire."""
from __future__ import annotations

import unicodedata


def cle_comparaison(texte: object) -> str:
    """« Algèbre  Linéaire » et « algebre lineaire » donnent la même clé."""
    sans_accents = "".join(c for c in unicodedata.normalize("NFKD", str(texte or "")) if not unicodedata.combining(c))
    return " ".join(sans_accents.lower().split())


def entier(valeur: object) -> int | None:
    """Entier d'une valeur de formulaire (chaîne), None si vide ou non numérique."""
    brut = str(valeur or "").strip()
    return int(brut) if brut.isdigit() else None

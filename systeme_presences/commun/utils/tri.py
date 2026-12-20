"""Clé de tri alphabétique : sans accents ni majuscules (« Élève » se range avec les « E »)."""
from __future__ import annotations

import unicodedata


def cle_tri(texte: str) -> str:
    decompose = unicodedata.normalize("NFD", texte or "")
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn").casefold()

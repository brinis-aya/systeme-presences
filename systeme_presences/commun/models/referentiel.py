"""Élément d'un référentiel (niveau, spécialité, matière, salle) : un identifiant et un nom."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Element:
    id: int
    nom: str

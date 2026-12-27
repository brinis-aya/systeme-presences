"""Taux de présence : présents / (présents + absents), arrondi 0,5 vers le haut ; None sans donnée."""
from __future__ import annotations


def taux_presence(presents: int, absents: int) -> int | None:
    total = presents + absents
    if total == 0:
        return None
    return int(presents * 100 / total + 0.5)

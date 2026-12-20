"""Description d'une section de navigation, partagée par les deux applications."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import flet as ft


@dataclass(frozen=True)
class Section:
    cle: str                      # identifiant stable (ex. "etudiants")
    libelle: str                  # texte court du menu
    titre: str                    # titre de la barre supérieure
    sous_titre: str
    icone: ft.IconData
    groupe: str = ""              # intitulé de groupe dans le menu ("" = sans intitulé)
    perimetre: str = ""           # ce que la section contiendra (affiché tant qu'elle n'est pas migrée)
    fabrique: Callable[[ft.Page, Callable[[str], None]], ft.Control] | None = None   # (page, naviguer) -> écran ; None = écran « en préparation »


def grouper(sections: tuple[Section, ...] | list[Section]) -> list[tuple[str, list[Section]]]:
    """Regroupe les sections consécutives de même groupe, en conservant l'ordre."""
    groupes: list[tuple[str, list[Section]]] = []
    for s in sections:
        if groupes and groupes[-1][0] == s.groupe:
            groupes[-1][1].append(s)
        else:
            groupes.append((s.groupe, [s]))
    return groupes


def valider_sections(sections: tuple[Section, ...] | list[Section]) -> None:
    cles = [s.cle for s in sections]
    if not cles:
        raise ValueError("Aucune section déclarée.")
    if len(set(cles)) != len(cles):
        raise ValueError(f"Clés de section en double : {sorted({c for c in cles if cles.count(c) > 1})}")

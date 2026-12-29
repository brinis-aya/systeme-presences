"""Boutons d'export (Excel / PDF) réutilisables : deux petits boutons icône avec infobulle."""
from __future__ import annotations

from typing import Callable

import flet as ft

from commun.utils.theme import Couleurs, Rayons


def _bouton(cle: str, icone: str, couleur: str, infobulle: str, on_click: Callable) -> ft.IconButton:
    return ft.IconButton(
        key=cle,
        icon=icone,
        icon_color=couleur,
        icon_size=20,
        tooltip=infobulle,
        on_click=on_click,
        style=ft.ButtonStyle(
            bgcolor=Couleurs.CARTE,
            side=ft.BorderSide(1, Couleurs.BORDURE),
            shape=ft.RoundedRectangleBorder(radius=Rayons.MOYEN),
        ),
    )


def boutons_export(on_excel: Callable[[], None], on_pdf: Callable[[], None]) -> list[ft.IconButton]:
    """[bouton Excel (vert), bouton PDF (rouge)] ; clés « export-excel » et « export-pdf »."""
    return [
        _bouton("export-excel", ft.Icons.TABLE_VIEW_OUTLINED, Couleurs.SUCCES, "Exporter en Excel",
                lambda e: on_excel()),
        _bouton("export-pdf", ft.Icons.PICTURE_AS_PDF_OUTLINED, Couleurs.DANGER, "Exporter en PDF",
                lambda e: on_pdf()),
    ]


def bouton_import(on_click: Callable, infobulle: str) -> ft.IconButton:
    """Bouton icône (violet) d'import d'un fichier."""
    return _bouton("import", ft.Icons.UPLOAD_FILE, Couleurs.PRIMAIRE, infobulle, on_click)


def bouton_ajout(on_click: Callable[[], None], infobulle: str) -> ft.IconButton:
    """Bouton « + » plein, l'action principale de la barre."""
    bouton = _bouton("ajouter", ft.Icons.ADD, Couleurs.BLANC, infobulle, lambda e: on_click())
    bouton.style.bgcolor = Couleurs.PRIMAIRE
    return bouton


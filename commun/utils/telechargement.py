"""Enregistrement d'un fichier généré (Excel, PDF…) chez l'utilisateur, commun aux deux applications.

En mode web, le navigateur télécharge le fichier ; en mode bureau, une fenêtre « Enregistrer sous » s'ouvre.
"""
from __future__ import annotations

import flet as ft


class Telechargeur:
    """Un seul sélecteur de fichier par page, créé à la première utilisation."""

    def __init__(self, page: ft.Page):
        self._page = page
        self._selecteur: ft.FilePicker | None = None

    def selecteur(self) -> ft.FilePicker:
        if self._selecteur is None:
            self._selecteur = ft.FilePicker()
            self._page.services.append(self._selecteur)
            self._page.update()
        return self._selecteur

    async def enregistrer(self, nom: str, contenu: bytes, *, titre_dialogue: str = "Enregistrer le fichier") -> None:
        """Lève l'exception d'origine en cas d'échec : à l'appelant d'afficher le message."""
        await self.selecteur().save_file(dialog_title=titre_dialogue, file_name=nom, src_bytes=contenu)
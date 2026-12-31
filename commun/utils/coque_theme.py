"""Coque au thème de la faculté : logo centré, barre supérieure violette ; menu et comportement inchangés."""
from __future__ import annotations

from datetime import datetime

import flet as ft

from commun.utils import style_faculte as s
from commun.utils.coque import CoquePrincipale
from commun.utils.navigation import Section

CLE_ACCUEIL, CLE_PROFIL = "tableau_de_bord", "profil"


class CoqueFaculte(CoquePrincipale):
    ESPACE = ""                      # « enseignant », « responsable »

    def salutation(self) -> str:
        return f"Bonjour {self._nom_utilisateur}"

    def actions_entete(self) -> list[ft.Control]:
        """Boutons propres à un espace, placés avant le profil."""
        return []

    def date_du_jour(self) -> str:
        return datetime.now().strftime("%d/%m/%Y")

    def _remplir(self) -> None:
        super()._remplir()
        self._racine.bgcolor = s.FOND

    def _entete(self, replie: bool) -> ft.Control:
        """Logo de la faculté et nom du système, centrés en haut du menu."""
        logo = ft.Image(src=s.image("logo.png"), width=48 if replie else 96, fit=ft.BoxFit.CONTAIN)
        return ft.Container(
            padding=ft.Padding(8, 16, 8, 10), alignment=ft.Alignment.CENTER, key="entete-menu",
            content=ft.Column(tight=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                logo,
                *([] if replie else [ft.Text("Système de\nGestion des Présences", size=14.5, color=ft.Colors.WHITE,
                                             weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)])]))

    def _barre_superieure(self, section: Section) -> ft.Control:
        mobile = self._mode == "mobile"
        accueil = section.cle == CLE_ACCUEIL
        titre = self.salutation() if accueil else section.titre
        sous_titre = f"Bienvenue sur votre espace {self.ESPACE}" if accueil else section.sous_titre
        profil = ft.PopupMenuButton(
            key="bouton-profil", tooltip="Mon compte",
            content=ft.Row(spacing=2, tight=True, controls=[
                ft.Container(width=42, height=42, border_radius=21, bgcolor=s.MENU_HAUT, alignment=ft.Alignment.CENTER,
                             content=ft.Icon(ft.Icons.PERSON, color=ft.Colors.WHITE, size=26)),
                ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, color=s.ENCRE)]),
            items=[ft.PopupMenuItem(content="Mon profil", icon=ft.Icons.PERSON_OUTLINE,
                                    on_click=lambda e: self.naviguer(CLE_PROFIL)),
                   ft.PopupMenuItem(content="Déconnexion", icon=ft.Icons.LOGOUT, on_click=self.demander_deconnexion)])
        date_du_jour = [] if mobile else [
            ft.Icon(ft.Icons.CALENDAR_MONTH, color=s.ENCRE, size=22),
            ft.Text(self.date_du_jour(), size=14, color=s.ENCRE, key="date-du-jour"),
            ft.Container(width=1, height=36, bgcolor=s.BORD, margin=ft.Margin.symmetric(horizontal=12))]
        return ft.Container(
            height=76, bgcolor=s.FOND, padding=ft.Padding.symmetric(horizontal=12 if mobile else 20),
            content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.IconButton(ft.Icons.MENU, icon_color=s.ENCRE, tooltip="Menu", on_click=self.basculer_menu,
                              key="bouton-menu"),
                ft.Container(width=5, height=46, border_radius=3, bgcolor=s.VIOLET),
                ft.Column(spacing=0, expand=True, alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.Row(spacing=8, controls=[
                        ft.Text(titre, size=18 if mobile else 22, weight=ft.FontWeight.BOLD, color=s.ENCRE, no_wrap=True,
                                overflow=ft.TextOverflow.ELLIPSIS, key="titre-section"),
                        *([ft.Icon(ft.Icons.WAVING_HAND, color=s.ORANGE, size=22)] if accueil else [])]),
                    *([] if mobile or not sous_titre else [
                        ft.Text(sous_titre, size=13.5, color=s.DOUX, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)])]),
                *date_du_jour, *self.actions_entete(), profil]))

"""Barre supérieure de l'Enseignant selon la maquette ; le menu est celui de la coque commune, avec son propre en-tête."""
from __future__ import annotations

import flet as ft

from app_enseignant.controllers.tableau_de_bord_controller import date_en_francais
from app_enseignant.views import style as s
from app_enseignant.services.tableau_de_bord_service import maintenant
from commun.utils.coque import CoquePrincipale
from commun.utils.navigation import Section

CLE_ACCUEIL, CLE_PROFIL = "tableau_de_bord", "profil"


class CoqueEnseignant(CoquePrincipale):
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
        titre = f"Bonjour {self._nom_utilisateur}" if accueil else section.titre
        sous_titre = "Bienvenue sur votre espace enseignant" if accueil else section.sous_titre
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
            ft.Text(date_en_francais(maintenant()), size=14, color=s.ENCRE, key="date-du-jour"),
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
                    *([] if mobile else [ft.Text(sous_titre, size=13.5, color=s.DOUX, no_wrap=True,
                                                 overflow=ft.TextOverflow.ELLIPSIS)])]),
                *date_du_jour, profil]))

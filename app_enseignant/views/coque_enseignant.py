"""Menu et barre supérieure de l'Enseignant selon la maquette ; le comportement reste celui de la coque commune."""
from __future__ import annotations

import flet as ft

from app_enseignant.controllers.tableau_de_bord_controller import date_en_francais
from app_enseignant.repositories.accueil_repository import AccueilRepository
from app_enseignant.views import style as s
from app_enseignant.services.tableau_de_bord_service import maintenant
from commun.utils.coque import CoquePrincipale
from commun.utils.navigation import Section

CLE_ACCUEIL, CLE_NOTIFICATIONS, CLE_PROFIL = "tableau_de_bord", "notifications", "profil"


class CoqueEnseignant(CoquePrincipale):
    def __init__(self, page: ft.Page, *, id_enseignant: int, **options):
        super().__init__(page, **options)
        self._id_enseignant = id_enseignant

    def _remplir(self) -> None:
        super()._remplir()
        self._racine.bgcolor = s.FOND

    def _sidebar(self) -> ft.Control:
        replie = self.replie and self._mode != "mobile"
        logo = ft.Image(src=s.image("logo.png"), width=52 if replie else 92, fit=ft.BoxFit.CONTAIN)
        entete = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4, controls=[
            ft.Container(padding=ft.Padding(0, 14, 0, 0), content=logo),
            *([] if replie else [ft.Text("Système de\nGestion des Présences", size=14.5, weight=ft.FontWeight.BOLD,
                                         color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER)])])
        elements = [self._element(section, replie) for section in self._sections]
        pied = ft.Column(spacing=8, controls=[
            ft.Divider(height=1, color=ft.Colors.with_opacity(0.25, ft.Colors.WHITE)),
            self._conteneur_element(
                [ft.Icon(ft.Icons.LOGOUT, color=ft.Colors.WHITE, size=22),
                 *([] if replie else [ft.Text("Déconnexion", size=14, color=ft.Colors.WHITE)])],
                replie, False, self.demander_deconnexion, infobulle="Déconnexion" if replie else None,
                cle="nav-deconnexion")])
        return ft.Container(
            expand=True, padding=ft.Padding(10, 0, 10, 16),
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                                       colors=[s.MENU_HAUT, s.MENU_BAS]),
            content=ft.Column(expand=True, spacing=12, controls=[
                entete,
                ft.Container(expand=True, content=ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, controls=elements)),
                pied]))

    def _element(self, section: Section, replie: bool) -> ft.Control:
        actif = section.cle == self._cle_active
        contenu: list[ft.Control] = [ft.Icon(section.icone, color=ft.Colors.WHITE, size=22)]
        if not replie:
            contenu.append(ft.Text(section.libelle, size=14, color=ft.Colors.WHITE, expand=True, no_wrap=True,
                                   weight=ft.FontWeight.W_600 if actif else ft.FontWeight.W_400))
        element = self._conteneur_element(contenu, replie, actif, lambda e, c=section.cle: self.naviguer(c),
                                          infobulle=section.libelle if replie else None, cle=f"nav-{section.cle}")
        element.gradient, element.shadow = None, None
        element.bgcolor = s.MENU_ACTIF if actif else None
        return element

    def _nb_notifications(self) -> int:
        try:
            return AccueilRepository().nb_notifications(self._id_enseignant)
        except Exception:
            return 0                       # la pastille est un confort : elle ne bloque jamais l'écran

    def _barre_superieure(self, section: Section) -> ft.Control:
        mobile = self._mode == "mobile"
        accueil = section.cle == CLE_ACCUEIL
        titre = f"Bonjour {self._nom_utilisateur}" if accueil else section.titre
        sous_titre = "Bienvenue sur votre espace enseignant" if accueil else section.sous_titre
        nombre = self._nb_notifications()
        cloche = ft.Stack(width=46, height=46, controls=[
            ft.IconButton(ft.Icons.NOTIFICATIONS, icon_color=s.ENCRE, icon_size=26, tooltip="Notifications",
                          key="bouton-notifications", on_click=lambda e: self.naviguer(CLE_NOTIFICATIONS)),
            *([ft.Container(right=2, top=2, width=19, height=19, border_radius=10, bgcolor=s.ROUGE,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(str(min(nombre, 99)), size=10, color=ft.Colors.WHITE,
                                            weight=ft.FontWeight.BOLD))] if nombre else [])])
        profil = ft.PopupMenuButton(
            key="bouton-profil", tooltip="Mon compte",
            content=ft.Row(spacing=2, tight=True, controls=[
                ft.Container(width=42, height=42, border_radius=21, bgcolor=s.MENU_HAUT, alignment=ft.Alignment.CENTER,
                             content=ft.Icon(ft.Icons.PERSON, color=ft.Colors.WHITE, size=26)),
                ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, color=s.ENCRE)]),
            items=[ft.PopupMenuItem(content=ft.Text(self._nom_utilisateur, weight=ft.FontWeight.BOLD), key="profil-nom"),
                   ft.PopupMenuItem(content="Mon profil", icon=ft.Icons.PERSON_OUTLINE,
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
                *date_du_jour, cloche, profil]))

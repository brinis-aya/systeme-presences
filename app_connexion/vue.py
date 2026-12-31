"""Écran d'authentification : l'image de la maquette en fond, les vrais champs posés par-dessus.

Toutes les positions sont exprimées en pixels de la maquette (1672 × 941) puis mises à l'échelle de la fenêtre.
"""
from __future__ import annotations

from typing import Callable

import flet as ft

LARGEUR, HAUTEUR = 1672, 941
VIOLET, VIOLET_FONCE, ENCRE = "#6D42D8", "#35208F", "#3A3478"
BORDURE, FOND_PAGE = "#D3CBF3", "#ECEAFD"


class VueConnexion:
    def __init__(self, page: ft.Page, on_valider: Callable[[str, str, bool], str | None], identifiant: str = ""):
        self._page, self._on_valider = page, on_valider
        self.identifiant, self.mot_de_passe = identifiant, ""
        self.souvenir = True
        self.message = ""
        self.zone = ft.Container(expand=True, alignment=ft.Alignment.CENTER, bgcolor=FOND_PAGE)
        self.redimensionner()

    def echelle(self) -> float:
        largeur = self._page.width if isinstance(self._page.width, (int, float)) and self._page.width else 1280
        hauteur = self._page.height if isinstance(self._page.height, (int, float)) and self._page.height else 720
        return max(0.35, min(largeur / LARGEUR, hauteur / HAUTEUR))

    def redimensionner(self) -> None:
        k = self.echelle()

        def place(controle: ft.Control, x: int, y: int, l: int, h: int) -> ft.Container:
            return ft.Container(left=x * k, top=y * k, width=l * k, height=h * k, content=controle,
                                alignment=ft.Alignment.CENTER_LEFT)

        def champ(indice: str, icone, valeur: str, attribut: str, secret: bool = False) -> ft.TextField:
            return ft.TextField(
                value=valeur, hint_text=indice, password=secret, can_reveal_password=secret, expand=True,
                height=73 * k, border_radius=14 * k, border_color=BORDURE, focused_border_color=VIOLET,
                border_width=2, filled=True, fill_color="#FBFAFF", text_size=23 * k, color=ENCRE,
                hint_style=ft.TextStyle(size=23 * k, color="#7D77AC"),
                content_padding=ft.Padding.symmetric(horizontal=16 * k, vertical=4),
                prefix_icon=ft.Icon(icone, size=34 * k, color=ENCRE),
                on_change=lambda e: setattr(self, attribut, e.control.value), on_submit=lambda e: self.valider())

        self.champ_identifiant = champ("Nom d’utilisateur", ft.Icons.PERSON, self.identifiant, "identifiant")
        self.champ_mot_de_passe = champ("Mot de passe", ft.Icons.LOCK, self.mot_de_passe, "mot_de_passe", secret=True)
        souvenir = ft.Row(spacing=4 * k, controls=[
            ft.Checkbox(value=self.souvenir, active_color=VIOLET, scale=max(0.8, 1.3 * k),
                        on_change=lambda e: setattr(self, "souvenir", e.control.value)),
            ft.Text("Se souvenir de moi", size=21 * k, color=ENCRE)])
        bouton = ft.Container(
            expand=True, height=82 * k, border_radius=16 * k, ink=True, alignment=ft.Alignment.CENTER,
            gradient=ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                                       colors=[VIOLET, VIOLET_FONCE]),
            on_click=lambda e: self.valider(),
            content=ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=28 * k, controls=[
                ft.Icon(ft.Icons.LOGIN, size=40 * k, color=ft.Colors.WHITE),
                ft.Text("Se connecter", size=28 * k, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)]))
        self.texte_message = ft.Text(self.message, size=20 * k, color="#C62828", expand=True,
                                     text_align=ft.TextAlign.CENTER)
        self.zone.content = ft.Stack(width=LARGEUR * k, height=HAUTEUR * k, controls=[
            ft.Image(src="connexion.png", width=LARGEUR * k, height=HAUTEUR * k, fit=ft.BoxFit.FILL),
            place(ft.Row(controls=[self.champ_identifiant]), 923, 436, 672, 74),
            place(ft.Row(controls=[self.champ_mot_de_passe]), 923, 538, 672, 74),
            place(souvenir, 918, 630, 400, 46),
            place(ft.Row(controls=[bouton]), 923, 698, 672, 84),
            place(ft.Row(controls=[self.texte_message]), 923, 795, 672, 60),
        ])

    def annoncer(self, message: str) -> None:
        self.message = self.texte_message.value = message

    def valider(self) -> None:
        message = self._on_valider(self.identifiant, self.mot_de_passe, self.souvenir)
        if message:                                   # échec : on reste sur la page
            self.annoncer(message)
            self.mot_de_passe = self.champ_mot_de_passe.value = ""
            self._page.update()

    def construire(self) -> ft.Control:
        return self.zone

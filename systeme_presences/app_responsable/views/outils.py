"""Briques d'interface communes aux écrans de gestion du Responsable (formulaires, lignes, recherche)."""
from __future__ import annotations

from typing import Callable, Sequence

import flet as ft

from commun.utils.composants import afficher_bandeau, bandeau_message
from commun.utils.theme import Couleurs, Espaces, Rayons


def style_champ() -> dict:
    return dict(border_radius=Rayons.PETIT + 2, border_color=Couleurs.BORDURE, focused_border_color=Couleurs.PRIMAIRE,
                filled=True, bgcolor=Couleurs.FOND)


def champ(libelle: str, valeur: str = "", indication: str = "", *, mot_de_passe: bool = False,
          autofocus: bool = False) -> ft.TextField:
    return ft.TextField(label=libelle, value=valeur, hint_text=indication, password=mot_de_passe,
                        can_reveal_password=mot_de_passe, autofocus=autofocus, **style_champ())


def recherche(on_change: Callable, indication: str) -> ft.TextField:
    return ft.TextField(hint_text=indication, prefix_icon=ft.Icons.SEARCH, on_change=on_change, dense=True,
                        expand=True, **style_champ())


def liste_deroulante(libelle: str, choix: Sequence[tuple[object, str]], valeur=None, *,
                     expand: bool = False) -> ft.Dropdown:
    return ft.Dropdown(label=libelle, value=None if valeur is None else str(valeur), expand=expand,
                       options=[ft.DropdownOption(key=str(k), text=t) for k, t in choix], **style_champ())


def entier(valeur: str | None) -> int | None:
    return None if valeur in (None, "", "tous") else int(valeur)


def ouvrir_formulaire(page: ft.Page, titre: str, controles: list, valider: Callable[[], str], *,
                      erreurs: type, apres: Callable[[str], None], largeur: int = 400,
                      hauteur: int | None = None) -> None:
    """Fenêtre de saisie : valider() renvoie le message de succès ou lève `erreurs` (affiché dans la fenêtre)."""
    bandeau = bandeau_message()

    def enregistrer(e=None) -> None:
        try:
            texte = valider()
        except erreurs as erreur:
            afficher_bandeau(bandeau, str(erreur), succes=False)
            page.update()
            return
        page.pop_dialog()
        apres(texte)
        page.update()

    for c in controles:
        if isinstance(c, ft.TextField):
            c.on_submit = enregistrer
    page.show_dialog(ft.AlertDialog(
        modal=True,
        title=ft.Text(titre, weight=ft.FontWeight.BOLD),
        content=ft.Column(tight=True, width=largeur, height=hauteur, spacing=Espaces.S,
                          scroll=ft.ScrollMode.AUTO if hauteur else None, controls=[*controles, bandeau]),
        shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
        actions=[
            ft.TextButton("Annuler", on_click=lambda e: page.pop_dialog()),
            ft.Button(content=ft.Text("Enregistrer"), on_click=enregistrer,
                      style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE)),
        ],
    ))


def ligne(contenu: list, actions: Sequence = ()) -> ft.Container:
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=Espaces.M, vertical=Espaces.S),
        border_radius=Rayons.PETIT + 2, bgcolor=Couleurs.FOND,
        content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=Espaces.S,
                       controls=[*contenu, *actions]))


def action(icone: ft.IconData, info: str, fonction: Callable, couleur: str | None = None) -> ft.IconButton:
    return ft.IconButton(icon=icone, tooltip=info, icon_color=couleur or Couleurs.PRIMAIRE, on_click=fonction)


def texte(valeur: str, *, gras: bool = False, couleur: str | None = None, taille: float = 14,
          expand: bool = False) -> ft.Text:
    return ft.Text(valeur, size=taille, weight=ft.FontWeight.W_600 if gras else ft.FontWeight.NORMAL,
                   color=couleur or Couleurs.TEXTE, expand=expand, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)


def bloc_texte(principal: str, secondaire: str) -> ft.Column:
    return ft.Column(spacing=0, expand=True, controls=[
        texte(principal, gras=True),
        texte(secondaire, taille=12, couleur=Couleurs.TEXTE_DOUX),
    ])

"""Composants Flet réutilisables (aucune logique métier, aucun accès aux données)."""
from __future__ import annotations

from typing import Callable

import flet as ft

from commun.utils.theme import Couleurs, Espaces, Rayons, degrade_marque, ombre_carte


def champ_texte(
    etiquette: str, *, indication: str = "", icone: ft.IconData | None = None,
    mot_de_passe: bool = False, on_submit: Callable | None = None,
    on_change: Callable | None = None, autofocus: bool = False,
) -> ft.Column:
    """Champ au style Java : étiquette au-dessus, champ arrondi dessous."""
    champ = ft.TextField(
        hint_text=indication,
        prefix_icon=icone,
        password=mot_de_passe,
        can_reveal_password=mot_de_passe,
        on_submit=on_submit,
        on_change=on_change,
        autofocus=autofocus,

        # Couleurs
        color="#202124",
        text_style=ft.TextStyle(color="#202124", size=14),
        bgcolor="#FFFFFF",
        filled=True,
        hint_style=ft.TextStyle(color="#777777"),
        cursor_color=Couleurs.PRIMAIRE,

        # Bordures
        border=ft.OutlineInputBorder(
            border_radius=Rayons.PETIT + 2,
            side=ft.BorderSide(color=Couleurs.BORDURE, width=1),
        ),

        content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
        text_size=14,
    )

    bloc = ft.Column(
        spacing=Espaces.S,
        data=champ,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text(
                etiquette,
                size=13,
                weight=ft.FontWeight.W_600,
                color="#202124",
            ),
            champ,
        ],
    )
    return bloc

def bouton_principal(texte: str, on_click: Callable, *, icone: ft.IconData | None = None, pleine_largeur: bool = True) -> ft.Button:
    return ft.Button(
        content=ft.Text(texte, size=14, weight=ft.FontWeight.BOLD), icon=icone, on_click=on_click,
        height=48, expand=pleine_largeur,
        style=ft.ButtonStyle(
            color=Couleurs.BLANC,
            bgcolor={ft.ControlState.DEFAULT: Couleurs.PRIMAIRE, ft.ControlState.HOVERED: Couleurs.PRIMAIRE_SURVOL,
                     ft.ControlState.DISABLED: Couleurs.TEXTE_DOUX},
            shape=ft.RoundedRectangleBorder(radius=Rayons.MOYEN - 2), elevation=0,
        ),
    )


def bouton_secondaire(texte: str, on_click: Callable, *, icone: ft.IconData | None = None) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        content=ft.Text(texte, size=14, weight=ft.FontWeight.W_600), icon=icone, on_click=on_click, height=44,
        style=ft.ButtonStyle(color=Couleurs.PRIMAIRE, side=ft.BorderSide(1.5, Couleurs.PRIMAIRE),
                             shape=ft.RoundedRectangleBorder(radius=Rayons.MOYEN - 2)),
    )


def carte(contenu: ft.Control, *, padding: int = Espaces.XL, largeur_max: int | None = None) -> ft.Container:
    return ft.Container(
        content=contenu, padding=padding, bgcolor=Couleurs.CARTE, border_radius=Rayons.GRAND,
        shadow=ombre_carte(), width=largeur_max,
    )


def pastille_logo(icone: ft.IconData = ft.Icons.SCHOOL, taille: int = 72) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icone, color=Couleurs.BLANC, size=taille * 0.5), width=taille, height=taille,
        alignment=ft.Alignment.CENTER, border_radius=taille / 3, gradient=degrade_marque(),
    )


# ---------- bandeau de message (succès / erreur) -----------------------------
def bandeau_message() -> ft.Container:
    """Bandeau masqué par défaut ; à piloter avec afficher_bandeau / masquer_bandeau."""
    return ft.Container(visible=False, border_radius=Rayons.PETIT + 2, padding=ft.Padding.symmetric(horizontal=14, vertical=10))


def afficher_bandeau(bandeau: ft.Container, texte: str, *, succes: bool) -> None:
    couleur, fond, icone = ((Couleurs.SUCCES, Couleurs.SUCCES_PALE, ft.Icons.CHECK_CIRCLE_OUTLINE) if succes
                            else (Couleurs.DANGER, Couleurs.DANGER_PALE, ft.Icons.ERROR_OUTLINE))
    bandeau.bgcolor = fond
    bandeau.content = ft.Row(
        spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[ft.Icon(icone, color=couleur, size=20),
                  ft.Text(texte, color=couleur, size=13, weight=ft.FontWeight.W_600, expand=True)],
    )
    bandeau.visible = True


def masquer_bandeau(bandeau: ft.Container) -> None:
    bandeau.visible = False
    bandeau.content = None


# ---------- dialogue de confirmation ------------------------------------------
def confirmer(page: ft.Page, titre: str, message: str, on_confirmer: Callable, *, libelle_ok: str = "OK", libelle_annuler: str = "Annuler") -> None:
    """Équivalent de AlertUtils.showConfirmationAlert : OK exécute on_confirmer, Annuler ferme."""
    def _ok(e):
        page.pop_dialog()
        on_confirmer()

    def _annuler(e):
        page.pop_dialog()

    page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text(titre, weight=ft.FontWeight.BOLD), content=ft.Text(message),
        shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
        actions=[ft.TextButton(libelle_annuler, on_click=_annuler, key="annuler"),
                 ft.Button(content=ft.Text(libelle_ok), on_click=_ok,
                           style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE))],
    ))


# =====================================================================
# Composants de tableau de bord (cartes de statistiques, sections, états vides)
# =====================================================================
from typing import Callable as _Callable   # noqa: E402


def teinte(couleur: str, opacite: float = 0.12) -> str:
    """Version très transparente d'une couleur, pour les fonds d'icônes et de pastilles."""
    return ft.Colors.with_opacity(opacite, couleur)


def pastille(texte: str, couleur: str) -> ft.Container:
    return ft.Container(
        content=ft.Text(texte, size=11, weight=ft.FontWeight.W_600, color=couleur, no_wrap=True),
        bgcolor=teinte(couleur, 0.14), border_radius=20, padding=ft.Padding.symmetric(horizontal=10, vertical=3),
    )


def icone_teintee(icone: ft.IconData, couleur: str, taille: int = 48) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icone, color=couleur, size=taille * 0.5), width=taille, height=taille,
        alignment=ft.Alignment.CENTER, border_radius=Rayons.MOYEN, bgcolor=teinte(couleur),
    )


def carte_statistique(icone: ft.IconData, titre: str, valeur: str, detail: str, couleur: str, *, cle: str | None = None) -> ft.Container:
    return ft.Container(
        key=cle, bgcolor=Couleurs.CARTE, border_radius=Rayons.GRAND, padding=Espaces.L - 4, shadow=ombre_carte(),
        border=ft.Border.all(1, Couleurs.BORDURE),
        content=ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            icone_teintee(icone, couleur, 52),
            ft.Column(spacing=2, expand=True, controls=[
                ft.Text(titre, size=12.5, color=Couleurs.TEXTE_DOUX, weight=ft.FontWeight.W_500, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(valeur, size=28, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, no_wrap=True, key=f"{cle}-valeur" if cle else None),
                ft.Text(detail, size=11.5, color=couleur, weight=ft.FontWeight.W_500, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
            ]),
        ]),
    )


def section(titre: str, icone: ft.IconData, contenu: ft.Control, *, detail: str | None = None, couleur: str = Couleurs.PRIMAIRE,
            cle: str | None = None, hauteur_contenu: int | None = None) -> ft.Container:
    """Carte avec en-tête. `hauteur_contenu` fixe la hauteur de la zone (le contenu y défile s'il est plus grand) :
    utile pour aligner plusieurs sections côte à côte."""
    if hauteur_contenu:
        contenu = ft.Container(height=hauteur_contenu, content=ft.Column(scroll=ft.ScrollMode.AUTO, controls=[contenu]))
    entete = ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=10, controls=[
        icone_teintee(icone, couleur, 36),
        ft.Text(titre, size=16, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
        *([pastille(detail, couleur)] if detail else []),
    ])
    return ft.Container(
        key=cle, bgcolor=Couleurs.CARTE, border_radius=Rayons.GRAND, padding=Espaces.L - 4, shadow=ombre_carte(),
        border=ft.Border.all(1, Couleurs.BORDURE),
        content=ft.Column(spacing=Espaces.M, controls=[entete, ft.Divider(height=1, color=Couleurs.BORDURE), contenu]),
    )


def etat_vide(icone: ft.IconData, texte: str, sous_texte: str | None = None) -> ft.Container:
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=Espaces.L), alignment=ft.Alignment.CENTER,
        content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6, tight=True, controls=[
            ft.Icon(icone, color=Couleurs.BORDURE, size=40),
            ft.Text(texte, size=13.5, color=Couleurs.TEXTE_DOUX, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
            *([ft.Text(sous_texte, size=12, color=Couleurs.TEXTE_DOUX, text_align=ft.TextAlign.CENTER)] if sous_texte else []),
        ]),
    )


@ft.control
class ZoneVivante(ft.Container):
    """Conteneur qui prévient quand il est affiché / retiré de la page (pour démarrer et arrêter une actualisation)."""
    on_monte: _Callable[[], None] | None = None
    on_demonte: _Callable[[], None] | None = None

    def did_mount(self):
        if self.on_monte:
            self.on_monte()

    def will_unmount(self):
        if self.on_demonte:
            self.on_demonte()

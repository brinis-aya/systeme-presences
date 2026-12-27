"""Petits outils d'affichage partagés par les écrans du Responsable (dialogues d'information, listes déroulantes)."""
from __future__ import annotations

import flet as ft

from commun.utils.theme import Couleurs, Espaces, Rayons


def paires(lignes) -> list[tuple[str, str]]:
    """Lignes (id, nom) -> [(« id », nom)] pour les filtres et listes déroulantes."""
    return [(str(r["id"]), r["nom"]) for r in lignes]


def informer(page: ft.Page, titre: str, contenu: ft.Control) -> None:
    page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text(titre, weight=ft.FontWeight.BOLD), shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
        content=contenu, actions=[ft.TextButton("Fermer", on_click=lambda e: page.pop_dialog(), style=ft.ButtonStyle(color=Couleurs.PRIMAIRE))]))


def tableau(colonnes: tuple[str, ...], lignes) -> ft.Control:
    """Tableau défilant horizontalement, sans pagination (les écrans filtrent avant d'afficher)."""
    return ft.Row(scroll=ft.ScrollMode.AUTO, controls=[ft.DataTable(
        columns=[ft.DataColumn(ft.Text(c, weight=ft.FontWeight.W_600)) for c in colonnes],
        rows=[ft.DataRow(cells=[ft.DataCell(ft.Text("" if v is None else str(v), size=13)) for v in ligne]) for ligne in lignes],
        heading_row_color=Couleurs.FOND, column_spacing=22, data_row_min_height=38)])


def ecran_indisponible(titre: str) -> ft.Control:
    """Écran de remplacement quand une section ne peut pas s'afficher : message clair, pas d'erreur brute."""
    return ft.Container(expand=True, alignment=ft.Alignment.CENTER, content=ft.Container(
        width=540, padding=Espaces.XL, border_radius=Rayons.GRAND, bgcolor=Couleurs.CARTE,
        border=ft.Border.all(1, "#FCA5A5"),
        content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=Espaces.M, tight=True, controls=[
            ft.Icon(ft.Icons.ERROR_OUTLINE, color="#B91C1C", size=40),
            ft.Text(f"« {titre} » n'a pas pu s'afficher", size=17, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE,
                    text_align=ft.TextAlign.CENTER),
            ft.Text("Vérifiez que la base est à jour, puis relancez l'application. Le détail figure dans le journal du serveur.",
                    size=13, color=Couleurs.TEXTE_DOUX, text_align=ft.TextAlign.CENTER),
        ])))

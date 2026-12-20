"""Graphiques légers construits avec des conteneurs Flet (aucune dépendance supplémentaire, thème respecté)."""
from __future__ import annotations

from typing import Sequence

import flet as ft

from commun.models.tableau_de_bord import Repartition
from commun.utils.composants import etat_vide
from commun.utils.theme import Couleurs, Espaces, degrade_marque


def _degrade_vertical() -> ft.LinearGradient:
    return ft.LinearGradient(begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER, colors=[Couleurs.ACCENT, Couleurs.PRIMAIRE])


def barres_horizontales(donnees: Sequence[Repartition], *, vide: str = "Aucune donnée") -> ft.Control:
    """Une barre par élément, longueur proportionnelle à la valeur (barre vide = 0)."""
    if not donnees:
        return etat_vide(ft.Icons.BAR_CHART, vide)
    maximum = max(d.valeur for d in donnees) or 1
    lignes = []
    for d in donnees:
        piste = [ft.Container(expand=d.valeur, height=12, border_radius=6, gradient=degrade_marque())] if d.valeur else []
        if maximum - d.valeur:
            piste.append(ft.Container(expand=maximum - d.valeur, height=12))
        lignes.append(ft.Row(spacing=Espaces.S + 4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(width=104, content=ft.Text(d.libelle, size=12.5, color=Couleurs.TEXTE, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, tooltip=d.libelle)),
            ft.Container(expand=True, height=12, border_radius=6, bgcolor=Couleurs.BORDURE, content=ft.Row(spacing=0, controls=piste)),
            ft.Container(width=32, content=ft.Text(str(d.valeur), size=13, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, text_align=ft.TextAlign.RIGHT)),
        ]))
    return ft.Column(spacing=Espaces.M - 2, controls=lignes)


def colonnes(donnees: Sequence[Repartition], *, hauteur: int = 150, vide: str = "Aucune donnée") -> ft.Control:
    """Histogramme vertical ; toutes les valeurs à zéro donnent un état vide."""
    if not donnees or not any(d.valeur for d in donnees):
        return etat_vide(ft.Icons.INSERT_CHART_OUTLINED, vide)
    maximum = max(d.valeur for d in donnees)
    cols = []
    for d in donnees:
        zone = [ft.Container(expand=maximum - d.valeur)] if maximum - d.valeur else []
        zone.append(ft.Container(expand=d.valeur, border_radius=ft.BorderRadius.only(top_left=8, top_right=8), gradient=_degrade_vertical())
                    if d.valeur else ft.Container(height=3, border_radius=2, bgcolor=Couleurs.BORDURE))
        cols.append(ft.Column(expand=1, spacing=6, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(str(d.valeur), size=12.5, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
            ft.Container(height=hauteur, width=28, content=ft.Column(spacing=0, controls=zone, expand=True)),
            ft.Text(d.libelle[:3], size=11.5, color=Couleurs.TEXTE_DOUX, tooltip=d.libelle),
        ]))
    return ft.Row(spacing=Espaces.S, alignment=ft.MainAxisAlignment.SPACE_AROUND, vertical_alignment=ft.CrossAxisAlignment.END, controls=cols)


def jauge_presence(presents: int, absents: int) -> ft.Control:
    """Anneau « présents / total » avec légende ; état vide tant qu'aucune présence n'est enregistrée."""
    total = presents + absents
    if total == 0:
        return etat_vide(ft.Icons.FACT_CHECK_OUTLINED, "Aucune présence enregistrée", "Le taux s'affichera dès qu'un rapport sera saisi.")
    taux = int(presents * 100 / total + 0.5)
    anneau = ft.Stack(width=132, height=132, controls=[
        ft.ProgressRing(value=presents / total, width=132, height=132, stroke_width=13, color=Couleurs.SUCCES, bgcolor=Couleurs.DANGER_PALE),
        ft.Container(width=132, height=132, alignment=ft.Alignment.CENTER, content=ft.Column(tight=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(f"{taux}%", size=26, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
            ft.Text("de présence", size=11, color=Couleurs.TEXTE_DOUX)])),
    ])

    def legende(couleur, libelle, valeur):
        return ft.Row(spacing=8, controls=[ft.Container(width=10, height=10, border_radius=5, bgcolor=couleur),
                                           ft.Text(f"{libelle} : ", size=12.5, color=Couleurs.TEXTE_DOUX),
                                           ft.Text(str(valeur), size=12.5, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)])
    return ft.Row(spacing=Espaces.L, alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
        anneau, ft.Column(spacing=8, tight=True, controls=[legende(Couleurs.SUCCES, "Présents", presents), legende(Couleurs.DANGER, "Absents", absents)])])

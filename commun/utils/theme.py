"""Thème visuel commun aux deux applications (Responsable et Enseignant).

Palette héritée de la version JavaFX (indigo #6366F1, bleu nuit #101830, fond #F8FAFC),
complétée d'un violet d'accent pour les dégradés. Toute couleur, tout rayon et tout
espacement passent par ce module : changer l'identité visuelle = modifier ce seul fichier.
"""
from __future__ import annotations

import flet as ft


class Couleurs:
    PRIMAIRE = "#6366F1"
    PRIMAIRE_SURVOL = "#4F46E5"
    PRIMAIRE_PALE = "#EEF2FF"
    ACCENT = "#8B5CF6"          # violet des dégradés
    MARINE = "#101830"          # sidebar et panneaux sombres
    MARINE_CLAIR = "#1B2547"
    FOND = "#F8FAFC"
    CARTE = "#FFFFFF"
    TEXTE = "#1E293B"
    TEXTE_DOUX = "#64748B"
    BORDURE = "#E2E8F0"
    DANGER = "#EF4444"
    DANGER_PALE = "#FEF2F2"
    SUCCES = "#10B981"
    SUCCES_PALE = "#ECFDF5"
    AVERTISSEMENT = "#F59E0B"
    INFO = "#3B82F6"
    CIEL = "#0EA5E9"
    BLANC = "#FFFFFF"


class Rayons:
    PETIT = 8
    MOYEN = 12
    GRAND = 16


class Espaces:
    XS = 4
    S = 8
    M = 16
    L = 24
    XL = 40


# Points de rupture (largeur de la fenêtre en pixels)
LARGEUR_TABLETTE = 768
LARGEUR_BUREAU = 1100


def mode_ecran(largeur: float | None) -> str:
    """'mobile' < 768 px <= 'tablette' < 1100 px <= 'bureau'. Largeur inconnue : 'bureau'."""
    if not largeur:
        return "bureau"
    if largeur < LARGEUR_TABLETTE:
        return "mobile"
    return "tablette" if largeur < LARGEUR_BUREAU else "bureau"


def degrade_marque() -> ft.LinearGradient:
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
        colors=[Couleurs.PRIMAIRE, Couleurs.ACCENT],
    )


def ombre_carte() -> ft.BoxShadow:
    return ft.BoxShadow(spread_radius=0, blur_radius=24, color=ft.Colors.with_opacity(0.10, "#0F172A"), offset=ft.Offset(0, 6))


def creer_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=Couleurs.PRIMAIRE, on_primary=Couleurs.BLANC,
            secondary=Couleurs.ACCENT, surface=Couleurs.CARTE, on_surface=Couleurs.TEXTE,
            error=Couleurs.DANGER, outline=Couleurs.BORDURE,
        ),
        visual_density=ft.VisualDensity.COMFORTABLE,
    )


def appliquer_theme(page: ft.Page, titre: str) -> None:
    """À appeler une fois au démarrage de chaque session."""
    page.title = titre
    page.theme = creer_theme()
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = Couleurs.FOND
    page.padding = 0
    page.spacing = 0

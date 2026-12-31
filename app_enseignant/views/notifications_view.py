"""Notifications concernant les séances de l'enseignant (consultation)."""
from __future__ import annotations

import flet as ft

from app_enseignant.repositories.accueil_repository import AccueilRepository
from app_enseignant.views import style as s
from commun.utils.composants import etat_vide

TYPES = {"ENSEIGNANT_ABSENT": "Enseignant absent", "ABSENCE_COLLECTIVE": "Procès-verbal d'absence collective"}


def creer_notifications(page: ft.Page, id_enseignant: int, repo: AccueilRepository | None = None) -> ft.Control:
    lignes = (repo or AccueilRepository()).notifications(id_enseignant)
    if not lignes:
        return ft.Container(expand=True, content=etat_vide(
            ft.Icons.NOTIFICATIONS_NONE, "Aucune notification", "Les alertes liées à vos séances apparaîtront ici."))

    def carte(n: dict) -> ft.Control:
        nouvelle = n["statut"] != "TRAITEE"
        return ft.Container(
            bgcolor=s.CARTE, border_radius=14, padding=14, border=ft.Border.all(1, s.BORD),
            content=ft.Row(spacing=14, controls=[
                ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE if nouvelle else ft.Icons.NOTIFICATIONS_NONE,
                        color=s.VIOLET if nouvelle else s.DOUX),
                ft.Column(expand=True, spacing=2, controls=[
                    ft.Text(TYPES.get(n["type"], n["type"] or "Notification"), weight=ft.FontWeight.BOLD, color=s.ENCRE),
                    ft.Text(n["contenu"], size=13, color=s.ENCRE),
                    ft.Text(f"{n['matiere']} • salle {n['salle']} • {n['dateenvoi'][:16]}", size=12, color=s.DOUX)])]))

    return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=10, controls=[carte(n) for n in lignes])

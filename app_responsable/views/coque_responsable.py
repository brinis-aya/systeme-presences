"""Coque du Responsable : le thème de la faculté, avec la cloche des notifications."""
from __future__ import annotations

import flet as ft

from app_responsable.controllers.tableau_de_bord_controller import date_en_francais
from app_responsable.services.suivi_service import SuiviService
from app_responsable.services.tableau_de_bord_service import maintenant
from commun.utils import style_faculte as s
from commun.utils.coque_theme import CoqueFaculte

CLE_NOTIFICATIONS = "notifications"


class CoqueResponsable(CoqueFaculte):
    ESPACE = "responsable"

    def salutation(self) -> str:
        return "Bonjour Monsieur le Responsable"

    def date_du_jour(self) -> str:
        return date_en_francais(maintenant())

    def _non_lues(self) -> int:
        try:
            return SuiviService().nb_non_traitees()
        except Exception:
            return 0                       # la pastille est un confort : elle ne bloque jamais l'écran

    def actions_entete(self) -> list[ft.Control]:
        nombre = self._non_lues()
        pastille = [ft.Container(right=0, top=2, height=19, width=19 if nombre < 10 else 24, border_radius=4,
                                 bgcolor=s.ROUGE, alignment=ft.Alignment.CENTER, key="pastille-notifications",
                                 content=ft.Text(str(min(nombre, 99)), size=10.5, color=ft.Colors.WHITE,
                                                 weight=ft.FontWeight.BOLD))] if nombre else []
        return [ft.Stack(width=48, height=46, controls=[
            ft.IconButton(ft.Icons.NOTIFICATIONS, icon_color=s.ENCRE, icon_size=26, tooltip="Notifications",
                          key="bouton-notifications", on_click=lambda e: self.naviguer(CLE_NOTIFICATIONS)),
            *pastille])]

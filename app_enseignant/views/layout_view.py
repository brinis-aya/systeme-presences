"""Layout principal de l'application Enseignant."""

from __future__ import annotations

import flet as ft

from commun.utils.theme import Couleurs, Espaces


class LayoutView:
    def __init__(self, page: ft.Page, compte: dict):
        self.page = page
        self.compte = compte
        self.page_actuelle = "tableau_de_bord"

        self.zone_contenu = ft.Container(
            expand=True,
            padding=Espaces.L,
            bgcolor="#F8FAFC",
            content=ft.Text("Zone de contenu"),
        )

        self.racine = self._construire()

    def _construire(self) -> ft.Control:
        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                self._construire_menu(),
                ft.VerticalDivider(width=1, color=Couleurs.BORDURE),
                ft.Column(
                    expand=True,
                    spacing=0,
                    controls=[
                        self._construire_barre_superieure(),
                        self.zone_contenu,
                    ],
                ),
            ],
        )

    def _construire_menu(self) -> ft.Control:
        return ft.Container(
            width=245,
            bgcolor=Couleurs.CARTE,
            padding=Espaces.M,
            content=ft.Column(
                expand=True,
                spacing=Espaces.M,
                controls=[
                    ft.Text(
                        "SYSTÃˆME DE PRÃ‰SENCE",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=Couleurs.PRIMAIRE,
                    ),
                    ft.Divider(color=Couleurs.BORDURE),
                    self._element_menu(
                        "Tableau de bord",
                        ft.Icons.DASHBOARD_OUTLINED,
                        "tableau_de_bord",
                    ),
                    self._element_menu(
                        "Emploi du temps",
                        ft.Icons.CALENDAR_MONTH_OUTLINED,
                        "emploi_du_temps",
                    ),
                    self._element_menu(
                        "Saisir les prÃ©sences",
                        ft.Icons.FACT_CHECK_OUTLINED,
                        "saisie_presence",
                    ),
                    self._element_menu(
                        "Mes Ã©tudiants",
                        ft.Icons.GROUP_OUTLINED,
                        "etudiants",
                    ),
                    ft.Container(expand=True),
                    ft.Divider(color=Couleurs.BORDURE),
                    ft.TextButton(
                        "DÃ©connexion",
                        icon=ft.Icons.LOGOUT,
                        on_click=self._deconnexion,
                    ),
                ],
            ),
        )

    def _element_menu(self, titre: str, icone, cle: str) -> ft.Control:
        return ft.Container(
            border_radius=8,
            content=ft.TextButton(
                titre,
                icon=icone,
                style=ft.ButtonStyle(
                    color=Couleurs.PRIMAIRE if self.page_actuelle == cle else Couleurs.TEXTE,
                ),
                on_click=lambda e: self.naviguer(cle),
            ),
        )

    def _construire_barre_superieure(self) -> ft.Control:
        return ft.Container(
            height=65,
            padding=ft.Padding.symmetric(horizontal=Espaces.L),
            bgcolor=Couleurs.CARTE,
            border=ft.Border.only(
                bottom=ft.BorderSide(1, Couleurs.BORDURE)
            ),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.END,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.ACCOUNT_CIRCLE_OUTLINED, color=Couleurs.PRIMAIRE),
                    ft.Text(
                        f"{self.compte['prenom']} {self.compte['nom']}",
                        color=Couleurs.TEXTE,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
            ),
        )

    def naviguer(self, destination: str) -> None:
        """Change la page affichÃ©e."""
        self.page_actuelle = destination

        if destination == "tableau_de_bord":
            from app_enseignant.views.tableau_de_bord_view import creer_tableau_de_bord

            contenu = creer_tableau_de_bord(self.page, self.compte["id"])

        elif destination == "emploi_du_temps":
            from app_enseignant.views.emploi_du_temps_view import creer_emploi_du_temps

            contenu = creer_emploi_du_temps(self.page, self.compte["id"])

        elif destination == "saisie_presence":
            from app_enseignant.views.saisie_presence_view import creer_saisie_presence

            contenu = creer_saisie_presence(self.page, self.compte["id"])

        elif destination == "etudiants":
            from app_enseignant.views.etudiants_view import creer_etudiants

            contenu = creer_etudiants(self.page, self.compte["id"])

        else:
            contenu = ft.Text(
                "Cette fonctionnalitÃ© sera bientÃ´t disponible.",
                color=Couleurs.TEXTE_DOUX,
            )



        self.zone_contenu.content = contenu
        self.page.update()

    def _deconnexion(self, e) -> None:
        self.page.controls.clear()
        from app_enseignant.views.connexion_view import ConnexionView
        from app_enseignant.controllers.connexion_controller import ConnexionController

        vue = ConnexionView(
            page=self.page,
            controller=ConnexionController(),
            on_succes=self._reouvrir_session,
        )
        self.page.add(vue.construire())
        self.page.update()

    def _reouvrir_session(self, compte: dict) -> None:
        self.compte = compte
        self.page.controls.clear()
        self.page.add(LayoutView(self.page, compte).racine)
        self.page.update()
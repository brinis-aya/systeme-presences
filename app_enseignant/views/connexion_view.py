"""Écran de connexion de l'Enseignant."""
from __future__ import annotations

import asyncio
from typing import Callable

import flet as ft

from app_enseignant.controllers.connexion_controller import ConnexionController, Statut
from commun.utils.composants import (
    afficher_bandeau, bandeau_message, bouton_principal, carte,
    champ_texte, masquer_bandeau, pastille_logo,
)
from commun.utils.theme import Couleurs, Espaces, Rayons, mode_ecran

DELAI_AVANT_OUVERTURE_S = 0.8

FONCTIONNALITES = (
    (ft.Icons.CALENDAR_MONTH_OUTLINED, "Consulter mon emploi du temps"),
    (ft.Icons.SCHOOL_OUTLINED, "Consulter mes listes d'étudiants"),
    (ft.Icons.FACT_CHECK_OUTLINED, "Gérer les présences de mes étudiants"),
)


class ConnexionView:
    def __init__(
        self,
        page: ft.Page,
        controller: ConnexionController,
        on_succes: Callable[[dict], None],
    ):
        self._page, self._controller, self._on_succes = page, controller, on_succes
        self._occupe = False

        self._bloc_user = champ_texte(
            "Nom d'utilisateur",
            indication="Entrez votre nom d'utilisateur",
            icone=ft.Icons.PERSON_OUTLINE,
            autofocus=True,
        )

        self._bloc_mdp = champ_texte(
            "Mot de passe",
            indication="Entrez votre mot de passe",
            icone=ft.Icons.LOCK_OUTLINE,
            mot_de_passe=True,
            on_submit=self._soumettre,
        )

        anim = ft.Animation(60, ft.AnimationCurve.EASE_IN_OUT)
        self._zone_user = ft.Container(content=self._bloc_user, animate_offset=anim)
        self._zone_mdp = ft.Container(content=self._bloc_mdp, animate_offset=anim)

        self._bandeau = bandeau_message()
        self._bouton = bouton_principal("Se connecter", self._soumettre)

    @property
    def champ_utilisateur(self) -> ft.TextField:
        return self._bloc_user.data

    @property
    def champ_mot_de_passe(self) -> ft.TextField:
        return self._bloc_mdp.data

    def construire(self) -> ft.Control:
        mode = mode_ecran(self._page.width)
        formulaire = self._zone_formulaire(mode)

        if mode == "mobile":
            return formulaire

        return ft.Row(
            spacing=0,
            expand=True,
            controls=[self._panneau_marque(mode), formulaire],
        )

    def redimensionner(self) -> None:
        self._page.controls.clear()
        self._page.add(self.construire())

    def _panneau_marque(self, mode: str) -> ft.Container:
        lignes = [
            ft.Row(
                spacing=14,
                controls=[
                    ft.Container(
                        content=ft.Icon(icone, color=Couleurs.BLANC, size=22),
                        width=42,
                        height=42,
                        alignment=ft.Alignment.CENTER,
                        border_radius=Rayons.MOYEN,
                        bgcolor=ft.Colors.with_opacity(0.16, Couleurs.BLANC),
                    ),
                    ft.Text(
                        texte,
                        color=ft.Colors.with_opacity(0.92, Couleurs.BLANC),
                        size=15,
                        expand=True,
                    ),
                ],
            )
            for icone, texte in FONCTIONNALITES
        ]

        return ft.Container(
            expand=5 if mode == "bureau" else 4,
            padding=ft.Padding.symmetric(
                horizontal=56 if mode == "bureau" else 36,
                vertical=48,
            ),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[Couleurs.MARINE, "#2E2A7A", Couleurs.PRIMAIRE],
            ),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=Espaces.L,
                controls=[
                    pastille_logo(taille=64),
                    ft.Text(
                        "Système de Gestion des Présences",
                        color=Couleurs.BLANC,
                        size=32 if mode == "bureau" else 26,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Text(
                        "Espace Enseignant",
                        color=ft.Colors.with_opacity(0.75, Couleurs.BLANC),
                        size=16,
                    ),
                    ft.Container(height=Espaces.S),
                    *lignes,
                ],
            ),
        )

    def _zone_formulaire(self, mode: str) -> ft.Container:
        entete = ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=Espaces.S + 4,
            controls=[
                pastille_logo(taille=64) if mode == "mobile" else ft.Container(height=0),
                ft.Text(
                    "Bienvenue",
                    size=26,
                    weight=ft.FontWeight.BOLD,
                    color=Couleurs.TEXTE,
                ),
                ft.Text(
                    "Connectez-vous à votre espace enseignant",
                    size=13,
                    color=Couleurs.TEXTE_DOUX,
                ),
            ],
        )

        corps = ft.Column(
            spacing=Espaces.L - 6,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                entete,
                ft.Container(height=4),
                self._zone_user,
                self._zone_mdp,
                self._bandeau,
                ft.Row(controls=[self._bouton]),
            ],
        )

        return ft.Container(
            expand=4 if mode != "mobile" else True,
            bgcolor=Couleurs.FOND,
            alignment=ft.Alignment.CENTER,
            padding=Espaces.M if mode == "mobile" else Espaces.XL,
            content=ft.Column(
                scroll=ft.ScrollMode.AUTO,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    carte(corps, padding=Espaces.XL - 5, largeur_max=420)
                ],
            ),
        )

    async def _soumettre(self, e=None) -> None:
        if self._occupe:
            return

        self._occupe = True
        self._bouton.disabled = True
        masquer_bandeau(self._bandeau)
        self._page.update()

        try:
            resultat = await asyncio.to_thread(
                self._controller.valider,
                self.champ_utilisateur.value,
                self.champ_mot_de_passe.value,
            )

            if resultat.reussi:
                afficher_bandeau(self._bandeau, resultat.message, succes=True)
                self._page.update()
                await asyncio.sleep(DELAI_AVANT_OUVERTURE_S)
                self._on_succes(resultat.compte)
                return

            afficher_bandeau(self._bandeau, resultat.message, succes=False)

            if resultat.statut is Statut.REFUSE:
                self.champ_mot_de_passe.value = ""

            self._page.update()

            if resultat.statut is Statut.CHAMPS_VIDES:
                await self._secouer(self._zone_user)
            elif resultat.statut is Statut.REFUSE:
                await self._secouer(self._zone_mdp)

        finally:
            self._occupe = False
            self._bouton.disabled = False
            self._page.update()

    async def _secouer(self, zone: ft.Container) -> None:
        for dx in (0.03, -0.03, 0.02, -0.02, 0.0):
            zone.offset = ft.Offset(dx, 0)
            self._page.update()
            await asyncio.sleep(0.06)
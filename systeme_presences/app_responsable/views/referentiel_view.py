"""Écrans des référentiels du Responsable : niveaux, spécialités, matières et salles.

Un même écran sert aux quatre référentiels (même forme : un nom unique). Les écritures passent par le
service, qui applique les règles et renvoie des messages lisibles. La vue n'accède jamais à la base.
"""
from __future__ import annotations

from typing import Callable

import flet as ft

from app_responsable.services.referentiel_service import (
    MATIERES, NIVEAUX, SALLES, SPECIALITES, ErreurReferentiel, ConfigReferentiel, ReferentielService,
)
from commun.models.referentiel import Element
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, confirmer, etat_vide, section
from commun.utils.theme import Couleurs, Espaces, Rayons


class EcranReferentiel:
    def __init__(self, page: ft.Page, service: ReferentielService, *, titre: str, icone: ft.IconData,
                 etiquette: str, indication: str):
        self._page, self._service = page, service
        self._titre, self._icone = titre, icone
        self._etiquette, self._indication = etiquette, indication
        self._bandeau = bandeau_message()
        self._compteur = ft.Text(size=12, color=Couleurs.TEXTE_DOUX)
        self._liste = ft.Column(spacing=Espaces.S, controls=[])
        self._recherche = ft.TextField(
            hint_text="Rechercher…", prefix_icon=ft.Icons.SEARCH, on_change=self._sur_recherche,
            border_radius=Rayons.PETIT + 2, border_color=Couleurs.BORDURE, focused_border_color=Couleurs.PRIMAIRE,
            filled=True, bgcolor=Couleurs.FOND, dense=True, expand=True,
        )
        self._remplir()

    def construire(self) -> ft.Control:
        contenu = ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=Espaces.S, controls=[
                self._recherche,
                bouton_principal("Ajouter", lambda e: self._ouvrir_formulaire(None), icone=ft.Icons.ADD,
                                 pleine_largeur=False),
            ]),
            self._bandeau,
            self._compteur,
            self._liste,
        ])
        return section(self._titre, self._icone, contenu)

    # ----- affichage -----------------------------------------------------
    def _remplir(self) -> None:
        recherche = (self._recherche.value or "").strip()
        elements = self._service.lister(recherche)
        self._compteur.value = f"{len(elements)} élément(s)"
        if elements:
            self._liste.controls = [self._ligne(e) for e in elements]
        elif recherche:
            self._liste.controls = [etat_vide(self._icone, "Aucun résultat pour cette recherche.")]
        else:
            self._liste.controls = [etat_vide(self._icone, "Aucun élément pour le moment.",
                                              "Utilisez le bouton « Ajouter ».")]

    def _ligne(self, element: Element) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=Espaces.M, vertical=Espaces.XS),
            border_radius=Rayons.PETIT + 2, bgcolor=Couleurs.FOND,
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(self._icone, color=Couleurs.PRIMAIRE, size=18),
                ft.Text(element.nom, size=14, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE, expand=True,
                        no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Modifier", icon_color=Couleurs.PRIMAIRE,
                              on_click=lambda e, el=element: self._ouvrir_formulaire(el)),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip="Supprimer", icon_color=Couleurs.DANGER,
                              on_click=lambda e, el=element: self._demander_suppression(el)),
            ]),
        )

    def _sur_recherche(self, e=None) -> None:
        self._remplir()
        self._page.update()

    # ----- actions -------------------------------------------------------
    def _ouvrir_formulaire(self, element: Element | None) -> None:
        champ = ft.TextField(
            value=element.nom if element else "", hint_text=self._indication, autofocus=True,
            border_radius=Rayons.PETIT + 2, border_color=Couleurs.BORDURE, focused_border_color=Couleurs.PRIMAIRE,
            filled=True, bgcolor=Couleurs.FOND,
        )
        bandeau = bandeau_message()

        def enregistrer(e=None) -> None:
            try:
                if element is None:
                    self._service.ajouter(champ.value or "")
                    texte = "Élément ajouté."
                else:
                    self._service.modifier(element, champ.value or "")
                    texte = "Modification enregistrée."
            except ErreurReferentiel as erreur:
                afficher_bandeau(bandeau, str(erreur), succes=False)
                self._page.update()
                return
            self._page.pop_dialog()
            afficher_bandeau(self._bandeau, texte, succes=True)
            self._remplir()
            self._page.update()

        champ.on_submit = enregistrer
        self._page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Modifier" if element else "Ajouter", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=360, spacing=Espaces.S, controls=[
                ft.Text(self._etiquette, size=13, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE),
                champ,
                bandeau,
            ]),
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            actions=[
                ft.TextButton("Annuler", on_click=lambda e: self._page.pop_dialog()),
                ft.Button(content=ft.Text("Enregistrer"), on_click=enregistrer,
                          style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE)),
            ],
        ))

    def _demander_suppression(self, element: Element) -> None:
        def supprimer() -> None:
            try:
                self._service.supprimer(element)
            except ErreurReferentiel as erreur:
                afficher_bandeau(self._bandeau, str(erreur), succes=False)
            else:
                afficher_bandeau(self._bandeau, f"« {element.nom} » supprimé.", succes=True)
            self._remplir()
            self._page.update()

        confirmer(self._page, "Supprimer", f"Supprimer « {element.nom} » ? Cette action est définitive.",
                  supprimer, libelle_ok="Supprimer")


# ----- fabriques branchées dans app_responsable/navigation.py -------------------
def _ecran_unique(page: ft.Page, config: ConfigReferentiel, **presentation) -> ft.Control:
    ecran = EcranReferentiel(page, ReferentielService(config), **presentation)
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, controls=[ecran.construire()])


def creer_niveaux_specialites(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
    niveaux = EcranReferentiel(page, ReferentielService(NIVEAUX), titre="Niveaux", icone=ft.Icons.LAYERS_OUTLINED,
                               etiquette="Nom du niveau", indication="Ex. L3, M1, D2")
    specialites = EcranReferentiel(page, ReferentielService(SPECIALITES), titre="Spécialités",
                                   icone=ft.Icons.ACCOUNT_TREE_OUTLINED, etiquette="Nom de la spécialité",
                                   indication="Ex. ISI")
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, controls=[
        ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, vertical_alignment=ft.CrossAxisAlignment.START,
                         controls=[
                             ft.Container(col={"xs": 12, "lg": 6}, content=niveaux.construire()),
                             ft.Container(col={"xs": 12, "lg": 6}, content=specialites.construire()),
                         ]),
    ])


def creer_matieres(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
    return _ecran_unique(page, MATIERES, titre="Matières", icone=ft.Icons.MENU_BOOK_OUTLINED,
                         etiquette="Nom de la matière", indication="Ex. Algorithmique")


def creer_salles(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
    return _ecran_unique(page, SALLES, titre="Salles", icone=ft.Icons.MEETING_ROOM_OUTLINED,
                         etiquette="Nom de la salle", indication="Ex. B2")

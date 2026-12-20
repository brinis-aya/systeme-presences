"""Écran de gestion des étudiants du Responsable.

Liste filtrable, ajout et modification dans une fenêtre, suppression après confirmation (avec le nombre
de listes et de présences qui disparaîtront), export Excel de la liste affichée. La vue ne touche jamais
à la base : tout passe par EtudiantService.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import flet as ft

from app_responsable.services.etudiant_service import ErreurEtudiant, EtudiantService
from commun.database.connexion import chemin_base
from commun.models.etudiant import Etudiant
from commun.utils.composants import (
    afficher_bandeau, bandeau_message, bouton_principal, bouton_secondaire, confirmer, etat_vide, section,
)
from commun.utils.theme import Couleurs, Espaces, Rayons


def _entier(valeur: str | None) -> int | None:
    return None if valeur in (None, "") else int(valeur)


def _style_champ() -> dict:
    return dict(border_radius=Rayons.PETIT + 2, border_color=Couleurs.BORDURE, focused_border_color=Couleurs.PRIMAIRE,
                filled=True, bgcolor=Couleurs.FOND)


class EcranEtudiants:
    def __init__(self, page: ft.Page, service: EtudiantService, dossier_exports: Path):
        self._page, self._service, self._dossier_exports = page, service, dossier_exports
        self._bandeau = bandeau_message()
        self._compteur = ft.Text(size=12, color=Couleurs.TEXTE_DOUX)
        self._liste = ft.Column(spacing=Espaces.S, controls=[])
        self._recherche = ft.TextField(
            hint_text="Rechercher un matricule, un nom, un niveau…", prefix_icon=ft.Icons.SEARCH,
            on_change=self._sur_recherche, dense=True, expand=True, **_style_champ())
        self._remplir()

    def construire(self) -> ft.Control:
        contenu = ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=Espaces.S, controls=[self._recherche]),
            ft.Row(spacing=Espaces.S, alignment=ft.MainAxisAlignment.END, controls=[
                bouton_secondaire("Exporter", self._exporter, icone=ft.Icons.FILE_DOWNLOAD_OUTLINED),
                bouton_principal("Ajouter", lambda e: self._ouvrir_formulaire(None), icone=ft.Icons.ADD,
                                 pleine_largeur=False),
            ]),
            self._bandeau,
            self._compteur,
            self._liste,
        ])
        return section("Étudiants", ft.Icons.SCHOOL_OUTLINED, contenu)

    # ----- affichage -----------------------------------------------------------
    def _remplir(self) -> None:
        recherche = (self._recherche.value or "").strip()
        etudiants = self._service.lister(recherche)
        self._compteur.value = f"{len(etudiants)} étudiant(s)"
        if etudiants:
            self._liste.controls = [self._ligne(e) for e in etudiants]
        elif recherche:
            self._liste.controls = [etat_vide(ft.Icons.SCHOOL_OUTLINED, "Aucun résultat pour cette recherche.")]
        else:
            self._liste.controls = [etat_vide(ft.Icons.SCHOOL_OUTLINED, "Aucun étudiant pour le moment.",
                                              "Utilisez le bouton « Ajouter ».")]

    def _ligne(self, e: Etudiant) -> ft.Control:
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=Espaces.M, vertical=Espaces.S),
            border_radius=Rayons.PETIT + 2, bgcolor=Couleurs.FOND,
            content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=Espaces.S, controls=[
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=8, vertical=4), border_radius=Rayons.PETIT,
                    bgcolor=Couleurs.PRIMAIRE_PALE,
                    content=ft.Text(e.matricule, size=12, weight=ft.FontWeight.W_600, color=Couleurs.PRIMAIRE)),
                ft.Column(spacing=0, expand=True, controls=[
                    ft.Text(f"{e.nom} {e.prenom}", size=14, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE,
                            no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(f"{e.niveau} · {e.specialite}", size=12, color=Couleurs.TEXTE_DOUX, no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS),
                ]),
                ft.IconButton(icon=ft.Icons.EDIT_OUTLINED, tooltip="Modifier", icon_color=Couleurs.PRIMAIRE,
                              on_click=lambda ev, el=e: self._ouvrir_formulaire(el)),
                ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip="Supprimer", icon_color=Couleurs.DANGER,
                              on_click=lambda ev, el=e: self._demander_suppression(el)),
            ]),
        )

    def _sur_recherche(self, e=None) -> None:
        self._remplir()
        self._page.update()

    # ----- actions -------------------------------------------------------------
    def _ouvrir_formulaire(self, etudiant: Etudiant | None) -> None:
        champ_matricule = ft.TextField(label="Matricule", value=etudiant.matricule if etudiant else "",
                                       hint_text="Chiffres uniquement", autofocus=True, **_style_champ())
        champ_nom = ft.TextField(label="Nom", value=etudiant.nom if etudiant else "", **_style_champ())
        champ_prenom = ft.TextField(label="Prénom", value=etudiant.prenom if etudiant else "", **_style_champ())
        dd_niveau = ft.Dropdown(
            label="Niveau", value=str(etudiant.niveau_id) if etudiant else None,
            options=[ft.DropdownOption(key=str(n.id), text=n.nom) for n in self._service.niveaux()])
        dd_specialite = ft.Dropdown(
            label="Spécialité", value=str(etudiant.specialite_id) if etudiant else None,
            options=[ft.DropdownOption(key=str(s.id), text=s.nom) for s in self._service.specialites()])
        bandeau = bandeau_message()

        def enregistrer(e=None) -> None:
            valeurs = dict(matricule=champ_matricule.value or "", nom=champ_nom.value or "",
                           prenom=champ_prenom.value or "", niveau_id=_entier(dd_niveau.value),
                           specialite_id=_entier(dd_specialite.value))
            try:
                if etudiant is None:
                    self._service.ajouter(**valeurs)
                    texte = "Étudiant ajouté."
                else:
                    self._service.modifier(etudiant.id, **valeurs)
                    texte = "Modification enregistrée."
            except ErreurEtudiant as erreur:
                afficher_bandeau(bandeau, str(erreur), succes=False)
                self._page.update()
                return
            self._page.pop_dialog()
            afficher_bandeau(self._bandeau, texte, succes=True)
            self._remplir()
            self._page.update()

        champ_matricule.on_submit = enregistrer
        self._page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Modifier l'étudiant" if etudiant else "Ajouter un étudiant", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=400, spacing=Espaces.S, controls=[
                champ_matricule, champ_nom, champ_prenom, dd_niveau, dd_specialite, bandeau]),
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            actions=[
                ft.TextButton("Annuler", on_click=lambda e: self._page.pop_dialog()),
                ft.Button(content=ft.Text("Enregistrer"), on_click=enregistrer,
                          style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE)),
            ],
        ))

    def _demander_suppression(self, etudiant: Etudiant) -> None:
        def supprimer() -> None:
            self._service.supprimer(etudiant)
            afficher_bandeau(self._bandeau, f"« {etudiant.prenom} {etudiant.nom} » supprimé.", succes=True)
            self._remplir()
            self._page.update()

        confirmer(self._page, "Supprimer l'étudiant", self._service.resume_suppression(etudiant), supprimer,
                  libelle_ok="Supprimer")

    def _exporter(self, e=None) -> None:
        chemin, nombre = self._service.exporter(self._dossier_exports, self._recherche.value or "")
        afficher_bandeau(self._bandeau, f"{nombre} étudiant(s) exporté(s) : {chemin}", succes=True)
        self._page.update()


def creer_etudiants(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
    """Fabrique branchée sur la section « Étudiants » (voir app_responsable/navigation.py)."""
    dossier_exports = chemin_base().parent / "exports"
    ecran = EcranEtudiants(page, EtudiantService(), dossier_exports)
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, controls=[ecran.construire()])

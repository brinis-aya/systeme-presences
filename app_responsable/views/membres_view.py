"""Membres d'une liste : les autres étudiants à gauche, la liste à droite, sélection multiple par clic."""
from __future__ import annotations

from dataclasses import replace
from typing import Callable

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.groupes_service import GroupesService
from commun.metier import ErreurMetier
from commun.utils import style_faculte as s
from commun.utils.boutons_export import bouton_import, boutons_export
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_secondaire
from commun.utils.ecran_liste import ConfigImport, ConfigListe, EcranListe
from commun.utils.texte import cle_comparaison


class Panneau:
    """Une colonne d'étudiants sélectionnables, avec recherche et sélection rapide."""

    def __init__(self, cle: str, charger: Callable[[], list[dict]], libelle_action: str, icone,
                 agir: Callable[[list[int]], None]):
        self.cle, self._charger, self._libelle, self._agir = cle, charger, libelle_action, agir
        self.choisis: set[int] = set()
        self.titre = ft.Text(size=15, weight=ft.FontWeight.BOLD, color=s.ENCRE)
        self.recherche = ft.TextField(hint_text="Rechercher (nom ou matricule)", prefix_icon=ft.Icons.SEARCH, dense=True,
                                      text_size=13, border_radius=10, border_color=s.BORD,
                                      on_change=lambda e: self.dessiner(True))
        self.liste = ft.ListView(expand=True, spacing=6)
        self.action = ft.FilledButton(icon=icone, key=f"action-{cle}", on_click=lambda e: self._agir(sorted(self.choisis)),
                                      style=ft.ButtonStyle(bgcolor={ft.ControlState.DEFAULT: s.VIOLET,
                                                                    ft.ControlState.DISABLED: s.BORD},
                                                           color=ft.Colors.WHITE, padding=16))
        self.etudiants: list[dict] = []

    def visibles(self) -> list[dict]:
        texte = cle_comparaison(self.recherche.value or "")
        return [e for e in self.etudiants if texte in cle_comparaison(f"{e['matricule']} {e['nom']} {e['prenom']}")]

    def recharger(self) -> None:
        self.etudiants = self._charger()
        self.choisis.clear()
        self.dessiner()

    def selectionner(self, combien: str) -> None:
        """combien : « tout », « moitie » ou « aucun », parmi les étudiants affichés."""
        ids = [e["id"] for e in self.visibles()]
        retenus = {"tout": ids, "moitie": ids[:(len(ids) + 1) // 2], "aucun": []}[combien]
        self.choisis = set(retenus)
        self.dessiner(True)

    def basculer(self, identifiant: int) -> None:
        self.choisis ^= {identifiant}
        self.dessiner(True)

    def _tuile(self, e: dict) -> ft.Control:
        choisi = e["id"] in self.choisis
        return ft.Container(
            key=f"{self.cle}-{e['id']}", ink=True, on_click=lambda _, i=e["id"]: self.basculer(i),
            bgcolor=s.PALE if choisi else s.CARTE, border_radius=10, padding=10,
            border=ft.Border.all(1.5 if choisi else 1, s.VIOLET if choisi else s.BORD),
            content=ft.Row(spacing=10, controls=[
                ft.Icon(ft.Icons.CHECK_CIRCLE if choisi else ft.Icons.RADIO_BUTTON_UNCHECKED,
                        color=s.VIOLET if choisi else s.DOUX, size=20),
                ft.Text(f"{e['nom']} {e['prenom']}", size=13, color=s.ENCRE, expand=True, no_wrap=True,
                        overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(e["matricule"], size=12, color=s.DOUX)]))

    def dessiner(self, mettre_a_jour: bool = False) -> None:
        self.liste.controls = [self._tuile(e) for e in self.visibles()] or [
            ft.Text("Aucun étudiant", color=s.DOUX, size=13)]
        self.action.content = f"{self._libelle} ({len(self.choisis)})"
        self.action.disabled = not self.choisis
        if mettre_a_jour:
            try:
                self.liste.page.update()
            except Exception:
                pass                       # pas encore affiché

    def construire(self) -> ft.Control:
        rapides = ft.Row(spacing=4, controls=[
            ft.TextButton(libelle, key=f"{self.cle}-{combien}", on_click=lambda e, c=combien: self.selectionner(c))
            for libelle, combien in (("Tout", "tout"), ("La moitié", "moitie"), ("Aucun", "aucun"))])
        return ft.Container(
            expand=True, bgcolor=s.CARTE, border_radius=14, padding=14, border=ft.Border.all(1, s.BORD),
            content=ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                self.titre, self.recherche, rapides, self.liste, self.action]))


class EcranMembres:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: GroupesService, groupe: dict,
                 config: ConfigListe, revenir: Callable):
        self._page, self._ctx, self._service, self._groupe = page, ctx, service, groupe
        self._revenir = revenir
        liste_id = int(groupe["id"])
        # la liste générique sert à l'import et aux exports ; ses panneaux sont rafraîchis après un import
        importer = ConfigImport(config.importer.analyser, self._apres_import(config.importer.importer),
                                config.importer.colonnes)
        self.outils = EcranListe(page, ctx, replace(config, importer=importer))
        self.bandeau = bandeau_message()
        self.disponibles = Panneau("disponibles", lambda: service.hors_groupe(liste_id), "Ajouter à la liste",
                                   ft.Icons.ARROW_FORWARD, self.ajouter)
        self.membres = Panneau("membres", lambda: service.membres(liste_id), "Retirer de la liste",
                               ft.Icons.ARROW_BACK, self.confirmer_retrait)
        self.rafraichir()

    def _apres_import(self, importer: Callable) -> Callable:
        def executer(apercu):
            message = importer(apercu)
            self.rafraichir()
            return message
        return executer

    def rafraichir(self) -> None:
        self.disponibles.recharger()
        self.membres.recharger()
        self.disponibles.titre.value = f"Autres étudiants ({len(self.disponibles.etudiants)})"
        self.membres.titre.value = f"Dans « {self._groupe['nom']} » ({len(self.membres.etudiants)})"
        self.outils.actualiser(mettre_a_jour=False)

    def _executer(self, operation: Callable, ids: list[int]) -> None:
        self._ctx.toucher()
        try:
            message = operation(self._ctx.compte, int(self._groupe["id"]), ids)
        except ErreurMetier as e:
            afficher_bandeau(self.bandeau, str(e), succes=False)
        else:
            self.rafraichir()
            afficher_bandeau(self.bandeau, message, succes=True)
        self._page.update()

    def ajouter(self, ids: list[int]) -> None:
        self._executer(self._service.ajouter_membres, ids)

    def retirer(self, ids: list[int]) -> None:
        self._executer(self._service.retirer_membres, ids)

    def confirmer_retrait(self, ids: list[int]) -> None:
        def oui(e):
            self._page.pop_dialog()
            self.retirer(ids)

        self._page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text("Retirer de la liste"),
            content=ft.Text(f"Retirer {len(ids)} étudiant(s) de « {self._groupe['nom']} » ?"),
            actions=[ft.TextButton("Annuler", on_click=lambda e: self._page.pop_dialog()),
                     ft.FilledButton("Retirer", on_click=oui)]))

    def construire(self) -> ft.Control:
        async def importer(e): await self.outils.importer()
        async def excel(): await self.outils.exporter("excel")
        async def pdf(): await self.outils.exporter("pdf")
        boutons = boutons_export(lambda: self._page.run_task(excel), lambda: self._page.run_task(pdf))
        entete = ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            bouton_secondaire("Retour aux listes", self._revenir, icone=ft.Icons.ARROW_BACK),
            ft.Text(f"Membres de la liste « {self._groupe['nom']} »", size=17, weight=ft.FontWeight.BOLD, color=s.ENCRE,
                    expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
            bouton_import(importer, "Importer des matricules (CSV ou Excel)"), *boutons])
        return ft.Column(expand=True, spacing=10, controls=[
            entete, self.bandeau, self.outils.bandeau,
            ft.Row(expand=True, spacing=14, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                   controls=[self.disponibles.construire(), self.membres.construire()])])

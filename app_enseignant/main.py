"""Point d'entrée de l'application Enseignant.

Déroulement :
  1. écran de connexion (inchangé : ConnexionView + ConnexionController) ;
  2. après une connexion réussie, ouverture directe de la coque commune (CoquePrincipale :
     sidebar + barre supérieure + zone centrale) sur le tableau de bord de l'enseignant ;
  3. la déconnexion ramène à l'écran de connexion.

Aucune page intermédiaire : la coque est construite avec le tableau de bord déjà chargé.
"""
from __future__ import annotations

import flet as ft

from app_enseignant.controllers.connexion_controller import ConnexionController
from app_enseignant.navigation import CLE_TABLEAU_DE_BORD, creer_sections
from app_enseignant.views.connexion_view import ConnexionView
from app_enseignant.views.coque_enseignant import CoqueEnseignant
from commun.repositories.planning import generer_seances
from commun.database.connexion import exiger_format_courant
from commun.utils.coque import CoquePrincipale
from commun.utils.theme import appliquer_theme

TITRE_FENETRE = "Système de Présence - Enseignant"
NOM_SYSTEME = "Système de Présence"
ROLE = "Enseignant"


def nom_affiche(compte: dict) -> str:
    """« Prénom Nom » de l'enseignant connecté ; à défaut, son identifiant."""
    complet = " ".join(p for p in (compte.get("prenom"), compte.get("nom")) if p)
    return complet.strip() or compte.get("username") or ROLE


class Application:
    def __init__(self, page: ft.Page):
        self.page = page
        self.vue_connexion: ConnexionView | None = None
        self.coque: CoquePrincipale | None = None

    # ---------- démarrage ---------------------------------------------------------------
    def demarrer(self) -> None:
        appliquer_theme(self.page, TITRE_FENETRE)
        self.page.on_resize = self._redimensionner
        self.afficher_connexion()

    # ---------- connexion ----------------------------------------------------------------
    def afficher_connexion(self) -> None:
        self.coque = None
        self.vue_connexion = ConnexionView(
            page=self.page,
            controller=ConnexionController(),
            on_succes=self.ouvrir_session,
        )
        self.page.controls.clear()
        self.page.add(self.vue_connexion.construire())
        self.page.update()

    # ---------- session --------------------------------------------------------------------
    def ouvrir_session(self, compte: dict) -> None:
        """Ouvre l'espace de l'enseignant directement sur son tableau de bord."""
        self.vue_connexion = None
        self.coque = CoqueEnseignant(
            self.page,
            id_enseignant=compte["id"],
            nom_systeme=NOM_SYSTEME,
            role=ROLE,
            nom_utilisateur=nom_affiche(compte),
            sections=creer_sections(compte["id"]),
            on_deconnexion=self.afficher_connexion,
            section_initiale=CLE_TABLEAU_DE_BORD,
        )
        self.page.controls.clear()
        self.page.add(self.coque.construire())
        self.page.update()

    # ---------- redimensionnement ------------------------------------------------------------
    def _redimensionner(self, e=None) -> None:
        if self.coque is not None:
            self.coque.redimensionner()
        elif self.vue_connexion is not None:
            self.vue_connexion.redimensionner()
            self.page.update()


def main(page: ft.Page):
    generer_seances()
    Application(page).demarrer()


if __name__ == "__main__":
    exiger_format_courant()
    ft.run(
        main,
        view=ft.AppView.WEB_BROWSER,
        host="127.0.0.1",
        port=8553,
    )
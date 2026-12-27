"""Point d'entrée de l'application Responsable (Flet, mode web).

    python -m app_responsable [--port 8550] [--host 127.0.0.1] [--sans-navigateur] [--sans-cdn]
"""
from __future__ import annotations

import argparse
import os

import flet as ft

from app_responsable.controllers.connexion_controller import ConnexionController
from app_responsable.views.connexion_view import ConnexionView
from app_responsable.contexte import ContexteResponsable
from app_responsable.navigation import sections_pour
from commun.database.connexion import chemin_base
from commun.database.mise_a_jour import assurer_a_jour
from commun.models.compte import CompteResponsable
from commun.utils.coque import CoquePrincipale
from commun.utils.theme import appliquer_theme

TITRE_CONNEXION = "Authentification - Système de Présence"
TITRE_SESSION = "Système de Présence - Responsable"


class Application:
    """Une instance par session de navigateur : chaque onglet a son propre état de connexion."""

    def __init__(self, page: ft.Page, controller: ConnexionController | None = None):
        self.page = page
        self._controller = controller or ConnexionController()
        self.compte: CompteResponsable | None = None
        self._vue_connexion: ConnexionView | None = None
        self.coque: CoquePrincipale | None = None

    def demarrer(self) -> None:
        appliquer_theme(self.page, TITRE_CONNEXION)
        self.page.on_resize = self._sur_redimensionnement
        self.afficher_connexion()

    def afficher_connexion(self) -> None:
        self.compte, self.coque = None, None
        self.page.title = TITRE_CONNEXION
        self._vue_connexion = ConnexionView(self.page, self._controller, self.ouvrir_session)
        self.page.controls.clear()
        self.page.add(self._vue_connexion.construire())
        self.page.update()

    def ouvrir_session(self, compte: CompteResponsable) -> None:
        self.compte = compte
        self._vue_connexion = None
        self.page.title = TITRE_SESSION
        self.coque = CoquePrincipale(
            self.page, nom_systeme="Système de Présence", role="Responsable", nom_utilisateur=compte.libelle,
            sections=sections_pour(ContexteResponsable(compte)), on_deconnexion=self.deconnecter)
        self.page.controls.clear()
        self.page.add(self.coque.construire())
        self.page.update()

    def deconnecter(self) -> None:
        """Java ferme la session puis quitte le programme ; sur le web on revient à l'écran de connexion."""
        self.afficher_connexion()

    def _sur_redimensionnement(self, e=None) -> None:
        if self._vue_connexion is not None:
            self._vue_connexion.redimensionner()
            self.page.update()
        elif self.coque is not None:
            self.coque.redimensionner()


def main(page: ft.Page) -> None:
    Application(page).demarrer()


def lancer() -> None:
    p = argparse.ArgumentParser(description="Application Responsable (web)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8550)
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur automatiquement")
    p.add_argument("--sans-cdn", action="store_true", help="servir le moteur de rendu localement (réseau sans accès Internet)")
    a = p.parse_args()
    try:
        sauvegarde = assurer_a_jour(chemin_base())
    except FileNotFoundError as erreur:
        raise SystemExit(str(erreur)) from None
    if sauvegarde:
        print(f"Base mise à jour vers le schéma courant. Sauvegarde conservée : {sauvegarde}")
    if a.sans_navigateur:
        os.environ["FLET_FORCE_WEB_SERVER"] = "true"  # sans cela, view=None lance le mode bureau (socket) hors Linux
    ft.run(main, host=a.host, port=a.port, view=None if a.sans_navigateur else ft.AppView.WEB_BROWSER, no_cdn=a.sans_cdn)


if __name__ == "__main__":
    lancer()

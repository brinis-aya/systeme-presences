"""Point d'entrée de l'application Administrateur (Flet, mode web).

    python -m app_admin [--port 8551] [--host 127.0.0.1] [--sans-navigateur] [--sans-cdn]
"""
from __future__ import annotations

import argparse
import asyncio
import os
import time

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.controllers.connexion_controller import ConnexionAdminController
from app_admin.navigation import sections_pour
from app_responsable.views.connexion_view import ConnexionView
from commun.database.connexion import exiger_format_courant
from commun.models.compte import CompteAdministrateur
from commun.utils.coque import CoquePrincipale
from commun.utils.theme import appliquer_theme

TITRE_CONNEXION = "Authentification - Administration"
TITRE_SESSION = "Système de Présence - Administrateur"
DUREE_INACTIVITE_S = 30 * 60          # ES-05
MSG_EXPIREE = "Session expirée après 30 minutes d'inactivité. Reconnectez-vous."
FONCTIONNALITES = (
    (ft.Icons.PEOPLE_OUTLINE, "Comptes, agents de service et badges"),
    (ft.Icons.MEETING_ROOM_OUTLINED, "Salles, points de contrôle, niveaux et spécialités"),
    (ft.Icons.RECEIPT_LONG_OUTLINED, "Journal des accès et historique"),
)


class Application:
    """Une instance par onglet de navigateur."""

    def __init__(self, page: ft.Page, controller: ConnexionAdminController | None = None, horloge=time.monotonic):
        self.page = page
        self._controller = controller or ConnexionAdminController()
        self._horloge = horloge
        self.compte: CompteAdministrateur | None = None
        self._vue_connexion: ConnexionView | None = None
        self.coque: CoquePrincipale | None = None
        self.derniere_activite = horloge()

    def demarrer(self) -> None:
        appliquer_theme(self.page, TITRE_CONNEXION)
        self.page.on_resize = self._sur_redimensionnement
        self.afficher_connexion()
        self.page.run_task(self._surveiller_inactivite)

    def afficher_connexion(self, message: str | None = None) -> None:
        self.compte, self.coque = None, None
        self.page.title = TITRE_CONNEXION
        self._vue_connexion = ConnexionView(self.page, self._controller, self.ouvrir_session,
                                            espace="Espace Administrateur", fonctionnalites=FONCTIONNALITES)
        if message:
            self._vue_connexion.annoncer(message)
        self.page.controls.clear()
        self.page.add(self._vue_connexion.construire())
        self.page.update()

    def ouvrir_session(self, compte: CompteAdministrateur) -> None:
        self.compte, self._vue_connexion = compte, None
        self.toucher()
        self.page.title = TITRE_SESSION
        self.coque = CoquePrincipale(
            self.page, nom_systeme="Système de Présence", role="Administrateur", nom_utilisateur=compte.libelle,
            sections=sections_pour(ContexteAdmin(compte, self.toucher)), on_deconnexion=self.deconnecter)
        self.page.controls.clear()
        self.page.add(self.coque.construire())
        self.page.update()

    def deconnecter(self) -> None:
        self.afficher_connexion()

    # ---------- ES-05 : expiration après 30 minutes sans activité ----------------------------------
    def toucher(self) -> None:
        self.derniere_activite = self._horloge()

    def verifier_expiration(self) -> bool:
        """Ferme la session si elle est inactive depuis trop longtemps. Retourne True si elle a expiré."""
        if self.compte is None or self._horloge() - self.derniere_activite < DUREE_INACTIVITE_S:
            return False
        self.afficher_connexion(MSG_EXPIREE)
        return True

    async def _surveiller_inactivite(self) -> None:
        while True:
            await asyncio.sleep(30)
            self.verifier_expiration()

    def _sur_redimensionnement(self, e=None) -> None:
        if self._vue_connexion is not None:
            self._vue_connexion.redimensionner()
            self.page.update()
        elif self.coque is not None:
            self.coque.redimensionner()


def main(page: ft.Page) -> None:
    Application(page).demarrer()


def lancer() -> None:
    p = argparse.ArgumentParser(description="Application Administrateur (web)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8551)
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur automatiquement")
    p.add_argument("--sans-cdn", action="store_true", help="servir le moteur de rendu localement (réseau sans accès Internet)")
    a = p.parse_args()
    exiger_format_courant()
    if a.sans_navigateur:
        os.environ["FLET_FORCE_WEB_SERVER"] = "true"  # sans cela, view=None lance le mode bureau (socket) hors Linux
    ft.run(main, host=a.host, port=a.port, view=None if a.sans_navigateur else ft.AppView.WEB_BROWSER, no_cdn=a.sans_cdn)


if __name__ == "__main__":
    lancer()

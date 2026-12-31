"""Point d'entrée unique du système.

    python -m app_connexion [--port 8550] [--host 127.0.0.1] [--sans-navigateur] [--sans-cdn]
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import flet as ft

from app_admin.main import Application as ApplicationAdmin
from app_connexion.authentification import AuthentificationUnique
from app_connexion.vue import VueConnexion
from app_enseignant.main import Application as ApplicationEnseignant
from app_responsable.main import Application as ApplicationResponsable
from commun.database.connexion import exiger_format_courant
from commun.repositories.planning import generer_seances
from commun.utils.theme import appliquer_theme

TITRE = "Authentification - Système de Gestion des Présences"
ASSETS = str(Path(__file__).resolve().parent / "assets")
CLE_SOUVENIR = "presences.identifiant"       # seul l'identifiant est mémorisé, jamais le mot de passe


class Portail:
    """Une instance par onglet : la page de connexion, puis l'espace correspondant au rôle."""

    def __init__(self, page: ft.Page, authentification: AuthentificationUnique | None = None):
        self.page = page
        self._auth = authentification or AuthentificationUnique()
        self.vue: VueConnexion | None = None
        self.session = None
        self.identifiant = ""
        self._surveillance = None

    def demarrer(self) -> None:
        self.afficher_connexion()
        self.page.run_task(self._relire_identifiant)

    def afficher_connexion(self, message: str | None = None) -> None:
        if self.session is not None:
            self.session.compte = self.session.coque = None
            self.session = None
        if self._surveillance is not None:
            self._surveillance.cancel()
            self._surveillance = None
        appliquer_theme(self.page, TITRE)
        self.page.padding = 0
        self.page.on_resize = self._redimensionner
        self.vue = VueConnexion(self.page, self._connecter, self.identifiant)
        if message:
            self.vue.annoncer(message)
        self.page.controls.clear()
        self.page.add(self.vue.construire())
        self.page.update()

    def _connecter(self, identifiant: str, mot_de_passe: str, souvenir: bool) -> str | None:
        role, compte, message = self._auth.valider(identifiant, mot_de_passe)
        if role is None:
            return message
        self.identifiant = identifiant.strip() if souvenir else ""
        self.page.run_task(self._memoriser, self.identifiant)
        self.vue = None
        self._ouvrir(role, compte)
        return None

    def _ouvrir(self, role: str, compte) -> None:
        """Ouvre l'espace existant du rôle ; sa déconnexion ramène à cette page."""
        classe = {"admin": ApplicationAdmin, "responsable": ApplicationResponsable,
                  "enseignant": ApplicationEnseignant}[role]
        session = classe(self.page)
        session.afficher_connexion = self.afficher_connexion
        if role == "responsable":
            session.deconnecter = self.afficher_connexion
        appliquer_theme(self.page, f"Système de Présence - {role.capitalize()}")
        self.page.on_resize = session._redimensionner if role == "enseignant" else session._sur_redimensionnement
        self.session = session
        session.ouvrir_session(compte)
        if role == "admin":                      # expiration après 30 minutes d'inactivité (ES-05)
            self._surveillance = self.page.run_task(session._surveiller_inactivite)

    def _redimensionner(self, e=None) -> None:
        if self.vue is not None:
            self.vue.redimensionner()
            self.page.update()

    async def _memoriser(self, identifiant: str) -> None:
        try:
            await ft.SharedPreferences().set(CLE_SOUVENIR, identifiant)
        except Exception:
            pass                                  # la mémorisation est un confort, jamais bloquante

    async def _relire_identifiant(self) -> None:
        try:
            valeur = await ft.SharedPreferences().get(CLE_SOUVENIR)
        except Exception:
            return
        if valeur and self.vue is not None and not self.vue.identifiant:
            self.identifiant = self.vue.identifiant = self.vue.champ_identifiant.value = valeur
            self.page.update()


def main(page: ft.Page) -> None:
    generer_seances()
    Portail(page).demarrer()


def lancer() -> None:
    p = argparse.ArgumentParser(description="Système de gestion des présences (web)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8550)
    p.add_argument("--sans-navigateur", action="store_true")
    p.add_argument("--sans-cdn", action="store_true")
    a = p.parse_args()
    exiger_format_courant()
    if a.sans_navigateur:
        os.environ["FLET_FORCE_WEB_SERVER"] = "true"
    ft.run(main, host=a.host, port=a.port, assets_dir=ASSETS,
           view=None if a.sans_navigateur else ft.AppView.WEB_BROWSER, no_cdn=a.sans_cdn)

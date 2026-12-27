"""Configuration : seuils de présence (Paramètres) et profil du Responsable (coordonnées, mot de passe)."""
from __future__ import annotations

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.parametres_service import DEFAUTS, LIBELLES, ParametresService
from app_responsable.services.profil_service import LONGUEUR_MIN_MOT_DE_PASSE, ProfilService
from commun.metier import ErreurMetier
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, carte
from commun.utils.theme import Couleurs, Espaces, Rayons


def _saisie(libelle: str, valeur: str = "", **options) -> ft.TextField:
    return ft.TextField(label=libelle, value=valeur, width=330, dense=True, border_radius=Rayons.PETIT + 2, **options)


class EcranParametres:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: ParametresService):
        self._page, self._ctx, self._service = page, ctx, service
        valeurs = service.lire()
        self._champs = {cle: _saisie(LIBELLES[cle], str(valeurs[cle]), keyboard_type=ft.KeyboardType.NUMBER)
                        for cle in DEFAUTS}
        self._bandeau = bandeau_message()
        self._derniere = (f"Dernière modification : {valeurs['modifie_le']} par {valeurs['modifie_par'] or '—'}"
                          if valeurs.get("modifie_le") else "Valeurs par défaut : aucune modification enregistrée.")

    def construire(self) -> ft.Control:
        return carte(ft.Column(spacing=Espaces.M, controls=[
            ft.Text("Seuils de présence", size=17, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
            ft.Text("Ces durées servent aux alertes et aux PV automatiques. Le délai de salle sans étudiant ne peut pas "
                    "être inférieur au seuil de retard.", size=13, color=Couleurs.TEXTE_DOUX),
            ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.M, controls=list(self._champs.values())),
            self._bandeau,
            ft.Row(controls=[bouton_principal("Enregistrer les seuils", self._enregistrer,
                                              icone=ft.Icons.SAVE_OUTLINED, pleine_largeur=False)]),
            ft.Text(self._derniere, size=12, color=Couleurs.TEXTE_DOUX),
            ft.Text("À noter : le serveur local n'applique pas encore ces valeurs ; il garde ses valeurs internes "
                    "tant qu'elles ne sont pas branchées.", size=12, italic=True, color=Couleurs.TEXTE_DOUX),
        ]), largeur_max=720)

    def _enregistrer(self, e=None) -> None:
        try:
            message = self._service.enregistrer(self._ctx.compte, {cle: c.value for cle, c in self._champs.items()})
        except ErreurMetier as erreur:
            afficher_bandeau(self._bandeau, str(erreur), succes=False)
        else:
            afficher_bandeau(self._bandeau, message, succes=True)
        self._page.update()


class EcranProfil:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: ProfilService):
        self._page, self._ctx, self._service = page, ctx, service
        profil = service.lire(ctx.compte)
        self._identifiant = _saisie("Nom d'utilisateur", profil["username"], read_only=True)
        self._nom = _saisie("Nom", profil["nom"])
        self._prenom = _saisie("Prénom", profil["prenom"])
        self._email = _saisie("Adresse e-mail", profil["email"])
        self._bandeau_profil = bandeau_message()
        self._actuel = _saisie("Mot de passe actuel", password=True, can_reveal_password=True)
        self._nouveau = _saisie(f"Nouveau mot de passe ({LONGUEUR_MIN_MOT_DE_PASSE} caractères minimum)", password=True,
                                can_reveal_password=True)
        self._confirmation = _saisie("Confirmer le nouveau mot de passe", password=True, can_reveal_password=True)
        self._bandeau_mdp = bandeau_message()

    def construire(self) -> ft.Control:
        return ft.Column(spacing=Espaces.L, scroll=ft.ScrollMode.AUTO, controls=[
            carte(ft.Column(spacing=Espaces.M, controls=[
                ft.Text("Coordonnées", size=17, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.M,
                       controls=[self._identifiant, self._nom, self._prenom, self._email]),
                self._bandeau_profil,
                ft.Row(controls=[bouton_principal("Enregistrer le profil", self._sauver_profil,
                                                  icone=ft.Icons.SAVE_OUTLINED, pleine_largeur=False)]),
            ]), largeur_max=900),
            carte(ft.Column(spacing=Espaces.M, controls=[
                ft.Text("Sécurité du compte", size=17, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.M,
                       controls=[self._actuel, self._nouveau, self._confirmation]),
                self._bandeau_mdp,
                ft.Row(controls=[bouton_principal("Changer le mot de passe", self._changer_mot_de_passe,
                                                  icone=ft.Icons.LOCK_OUTLINE, pleine_largeur=False)]),
            ]), largeur_max=900),
        ])

    def _sauver_profil(self, e=None) -> None:
        try:
            message = self._service.modifier(self._ctx.compte, self._nom.value or "", self._prenom.value or "",
                                             self._email.value or "")
        except ErreurMetier as erreur:
            afficher_bandeau(self._bandeau_profil, str(erreur), succes=False)
        else:
            afficher_bandeau(self._bandeau_profil, message, succes=True)
        self._page.update()

    def _changer_mot_de_passe(self, e=None) -> None:
        try:
            message = self._service.changer_mot_de_passe(self._ctx.compte, self._actuel.value or "",
                                                         self._nouveau.value or "", self._confirmation.value or "")
        except ErreurMetier as erreur:
            afficher_bandeau(self._bandeau_mdp, str(erreur), succes=False)
        else:
            afficher_bandeau(self._bandeau_mdp, message, succes=True)
            self._actuel.value = self._nouveau.value = self._confirmation.value = ""
        self._page.update()


def ecran_parametres(page: ft.Page, ctx: ContexteResponsable, service: ParametresService | None = None) -> ft.Control:
    return EcranParametres(page, ctx, service or ParametresService()).construire()


def ecran_profil(page: ft.Page, ctx: ContexteResponsable, service: ProfilService | None = None) -> ft.Control:
    return EcranProfil(page, ctx, service or ProfilService()).construire()

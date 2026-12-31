"""Sections de navigation de l'application Enseignant.

Ce module ne contient aucune logique métier : il décrit seulement le menu (groupes, libellés,
titres, icônes) et indique, pour chaque section, la fonction existante qui construit l'écran.
Les écrans eux-mêmes (views/) ne sont pas modifiés. Ils sont importés au moment de l'affichage
de la section, comme le faisait l'ancien layout_view.py.

La coque commune (commun/utils/coque.py) appelle chaque fabrique avec (page, naviguer) ;
l'identifiant de l'enseignant connecté est donc capturé ici, à la création des sections.
"""
from __future__ import annotations

from typing import Callable

import flet as ft

from commun.utils.navigation import Section

CLE_TABLEAU_DE_BORD = "tableau_de_bord"
CLE_EMPLOI_DU_TEMPS = "emploi_du_temps"
CLE_ETUDIANTS = "etudiants"
CLE_SAISIE_PRESENCE = "saisie_presence"
CLE_PROFIL = "profil"
CLE_NOTIFICATIONS = "notifications"

CLES = (CLE_TABLEAU_DE_BORD, CLE_EMPLOI_DU_TEMPS, CLE_SAISIE_PRESENCE, CLE_ETUDIANTS, CLE_NOTIFICATIONS, CLE_PROFIL)


def _fabrique_tableau_de_bord(id_enseignant: int) -> Callable[[ft.Page, Callable[[str], None]], ft.Control]:
    def fabrique(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
        from app_enseignant.views.tableau_de_bord_view import creer_tableau_de_bord
        return creer_tableau_de_bord(page, id_enseignant, naviguer)
    return fabrique


def _fabrique_emploi_du_temps(id_enseignant: int) -> Callable[[ft.Page, Callable[[str], None]], ft.Control]:
    def fabrique(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
        from app_enseignant.views.emploi_du_temps_view import creer_emploi_du_temps
        return creer_emploi_du_temps(page, id_enseignant)
    return fabrique


def _fabrique_etudiants(id_enseignant: int) -> Callable[[ft.Page, Callable[[str], None]], ft.Control]:
    def fabrique(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
        from app_enseignant.views.etudiants_view import creer_etudiants
        return creer_etudiants(page, id_enseignant)
    return fabrique


def _fabrique_saisie_presence(id_enseignant: int) -> Callable[[ft.Page, Callable[[str], None]], ft.Control]:
    def fabrique(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
        from app_enseignant.views.saisie_presence_view import creer_saisie_presence
        return creer_saisie_presence(page, id_enseignant)
    return fabrique

def _fabrique_profil(id_enseignant):
    def fabrique(page, naviguer):
        from app_enseignant.views.profil_view import creer_profil
        return creer_profil(page, id_enseignant)

    return fabrique

def _fabrique_notifications(id_enseignant):
    def fabrique(page, naviguer):
        from app_enseignant.views.notifications_view import creer_notifications
        return creer_notifications(page, id_enseignant)

    return fabrique


def creer_sections(id_enseignant: int) -> tuple[Section, ...]:
    """Sections du menu de l'enseignant `id_enseignant`, dans l'ordre d'affichage."""
    return (
        Section(
            cle=CLE_TABLEAU_DE_BORD,
            libelle="Tableau de bord",
            titre="Tableau de bord",
            sous_titre="Vue d'ensemble de vos étudiants, séances et présences",
            icone=ft.Icons.DASHBOARD_OUTLINED,
            groupe="",
            perimetre="Statistiques, prochaines séances, alertes d'absences et graphiques de présence.",
            fabrique=_fabrique_tableau_de_bord(id_enseignant),
        ),
        Section(
            cle=CLE_EMPLOI_DU_TEMPS,
            libelle="Emploi du temps",
            titre="Mon emploi du temps",
            sous_titre="Consultez vos séances par jour",
            icone=ft.Icons.CALENDAR_MONTH_OUTLINED,
            groupe="Enseignement",
            perimetre="Séances de la semaine, filtrées par jour.",
            fabrique=_fabrique_emploi_du_temps(id_enseignant),
        ),
        Section(
            cle=CLE_SAISIE_PRESENCE,
            libelle="Saisie des présences",
            titre="Listes de présence",
            sous_titre="Choisissez une liste pour consulter et corriger les présences",
            icone=ft.Icons.FACT_CHECK_OUTLINED,
            groupe="Présences",
            perimetre="Cartes de vos listes, puis fiche de présence par matière et type (P / R / A), avec correction et export.",
            fabrique=_fabrique_saisie_presence(id_enseignant),
        ),
        Section(
            cle=CLE_ETUDIANTS,
            libelle="Mes étudiants",
            titre="Mes étudiants",
            sous_titre="Consultez les étudiants de vos groupes",
            icone=ft.Icons.GROUP_OUTLINED,
            groupe="Enseignement",
            perimetre="Liste des étudiants de vos groupes, avec recherche et filtre par groupe.",
            fabrique=_fabrique_etudiants(id_enseignant),
        ),
        Section(
            cle=CLE_NOTIFICATIONS,
            libelle="Notifications",
            titre="Notifications",
            sous_titre="Alertes liées à vos séances",
            icone=ft.Icons.NOTIFICATIONS_OUTLINED,
            groupe="Compte",
            fabrique=_fabrique_notifications(id_enseignant),
        ),
        Section(
            cle=CLE_PROFIL,
            libelle="Mon profil",
            titre="Mon profil",
            sous_titre="Informations personnelles et professionnelles",
            icone=ft.Icons.PERSON_OUTLINE,
            groupe="Compte",
            fabrique=_fabrique_profil(id_enseignant),
        ),
    )
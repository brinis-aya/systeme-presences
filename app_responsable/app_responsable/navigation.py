"""Sections de l'application Responsable (ordre du menu), reprises de la version TypeScript de référence.

SECTIONS décrit le menu. sections_pour(contexte) y branche les écrans, liés à la session connectée.
"""
from __future__ import annotations

import dataclasses
import logging
from typing import Callable

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.views.aide import ecran_indisponible
from app_responsable.views.consultation_views import ecran_enseignants, ecran_etudiants, ecran_salles
from app_responsable.views.parametres_profil_views import ecran_parametres, ecran_profil
from app_responsable.views.pedagogie_views import ecran_emplois_du_temps, ecran_groupes, ecran_matieres
from app_responsable.views.rapports_view import ecran_rapports
from app_responsable.views.suivi_views import ecran_corrections, ecran_notifications, ecran_pv
from app_responsable.views.tableau_de_bord_view import creer_tableau_de_bord
from commun.utils.navigation import Section

journal = logging.getLogger(__name__)

SECTIONS: tuple[Section, ...] = (
    Section("tableau_de_bord", "Tableau de bord", "Tableau de bord", "Vue d'ensemble du département Mathématiques & Informatique",
            ft.Icons.DASHBOARD_OUTLINED, perimetre="Statistiques générales, cours en cours, salles libres et activité récente."),
    Section("emplois_du_temps", "Emploi du temps", "Emploi du temps", "Planification Cours / TD / TP avec détection de conflits",
            ft.Icons.CALENDAR_MONTH_OUTLINED, "Pédagogie", perimetre="Séances avec contrôle des conflits de salle, d'enseignant et de groupe."),
    Section("groupes", "Groupes", "Groupes & listes", "Gestion des groupes et des listes d'étudiants",
            ft.Icons.LIST_ALT_OUTLINED, "Pédagogie", perimetre="Groupes, membres et import par matricule."),
    Section("matieres", "Matières", "Matières", "Catalogue des modules académiques",
            ft.Icons.MENU_BOOK_OUTLINED, "Pédagogie", perimetre="Ajout, modification, suppression et import des matières."),
    Section("etudiants", "Étudiants", "Étudiants", "Consultation des statistiques individuelles",
            ft.Icons.SCHOOL_OUTLINED, "Consultation", perimetre="Statistiques de présence par étudiant."),
    Section("enseignants", "Enseignants", "Enseignants", "Consultation de la charge horaire et des absences",
            ft.Icons.BADGE_OUTLINED, "Consultation", perimetre="Charge horaire et absences signalées."),
    Section("salles", "Salles", "Salles", "Occupation hebdomadaire et disponibilité en direct",
            ft.Icons.MEETING_ROOM_OUTLINED, "Consultation", perimetre="Occupation et disponibilité en direct."),
    Section("notifications", "Notifications", "Notifications", "Alertes absences enseignants et salles vides",
            ft.Icons.NOTIFICATIONS_OUTLINED, "Suivi & contrôle", perimetre="Alertes à traiter, traitement tracé."),
    Section("pv", "Procès-verbaux", "Procès-verbaux (PV)", "PV d'absence collective",
            ft.Icons.REPORT_PROBLEM_OUTLINED, "Suivi & contrôle", perimetre="Liste des PV, filtres et export."),
    Section("historique_corrections", "Corrections", "Historique des corrections", "Journal des modifications de présence",
            ft.Icons.HISTORY, "Suivi & contrôle", perimetre="Corrections faites par les enseignants."),
    Section("rapports", "Rapports", "Rapports & statistiques", "Exports officiels PDF et Excel",
            ft.Icons.INSERT_CHART_OUTLINED, "Analyse", perimetre="8 modèles de rapports, statistiques et exports."),
    Section("parametres", "Paramètres", "Paramètres des seuils", "Seuils de retard, alertes et PV automatiques",
            ft.Icons.TUNE, "Configuration", perimetre="Durées des seuils de présence."),
    Section("profil", "Mon profil", "Mon profil", "Coordonnées et sécurité du compte",
            ft.Icons.PERSON_OUTLINE, "Configuration", perimetre="Coordonnées et mot de passe."),
)

ECRANS: dict[str, Callable[[ft.Page, Callable[[str], None], ContexteResponsable], ft.Control]] = {
    "tableau_de_bord": lambda page, naviguer, ctx: creer_tableau_de_bord(page, naviguer),
    "emplois_du_temps": lambda page, naviguer, ctx: ecran_emplois_du_temps(page, ctx),
    "groupes": lambda page, naviguer, ctx: ecran_groupes(page, ctx),
    "matieres": lambda page, naviguer, ctx: ecran_matieres(page, ctx),
    "etudiants": lambda page, naviguer, ctx: ecran_etudiants(page, ctx),
    "enseignants": lambda page, naviguer, ctx: ecran_enseignants(page, ctx),
    "salles": lambda page, naviguer, ctx: ecran_salles(page, ctx),
    "notifications": lambda page, naviguer, ctx: ecran_notifications(page, ctx),
    "pv": lambda page, naviguer, ctx: ecran_pv(page, ctx),
    "historique_corrections": lambda page, naviguer, ctx: ecran_corrections(page, ctx),
    "rapports": lambda page, naviguer, ctx: ecran_rapports(page, ctx),
    "parametres": lambda page, naviguer, ctx: ecran_parametres(page, ctx),
    "profil": lambda page, naviguer, ctx: ecran_profil(page, ctx),
}


def _securise(section: Section, contexte: ContexteResponsable) -> Callable[[ft.Page, Callable[[str], None]], ft.Control]:
    """Un écran qui lève une erreur (base non à jour, donnée inattendue) affiche un message, sans faire tomber l'application."""
    def fabrique(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
        try:
            return ECRANS[section.cle](page, naviguer, contexte)
        except Exception:
            journal.exception("Écran « %s » indisponible", section.cle)
            return ecran_indisponible(section.titre)
    return fabrique


def sections_pour(contexte: ContexteResponsable) -> tuple[Section, ...]:
    """Menu de la session : chaque section ouvre son écran avec le compte connecté."""
    return tuple(dataclasses.replace(s, fabrique=_securise(s, contexte)) for s in SECTIONS)

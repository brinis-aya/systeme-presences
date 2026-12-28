"""Sections de l'application Responsable (ordre du menu). Titres et sous-titres : ceux de la version Java.

Pour brancher un écran migré : renseigner `fabrique` de la section (fonction (page, naviguer) -> contrôle Flet).
"""
from __future__ import annotations

from dataclasses import replace

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.views.consultation_views import ecran_enseignants, ecran_etudiants, ecran_salles
from app_responsable.views.emploi_du_temps_view import ecran_emploi_du_temps
from app_responsable.views.pedagogie_views import ecran_groupes, ecran_matieres
from app_responsable.views.rapports_views import ecran_niveaux_specialites, ecran_rapports
from app_responsable.views.parametres_profil_views import ecran_parametres, ecran_profil
from app_responsable.views.suivi_views import ecran_corrections, ecran_notifications, ecran_pv
from app_responsable.views.tableau_de_bord_view import creer_tableau_de_bord
from commun.utils.navigation import Section

SECTIONS: tuple[Section, ...] = (
    Section("tableau_de_bord", "Tableau de bord", "Tableau de bord", "Vue d'ensemble du système", ft.Icons.DASHBOARD_OUTLINED,
            perimetre="Statistiques générales, cours en cours, salles libres et activité récente.", fabrique=creer_tableau_de_bord),
    Section("etudiants", "Étudiants", "Gestion des étudiants", "Inscription et gestion des étudiants", ft.Icons.SCHOOL_OUTLINED, "Gestion",
            perimetre="Ajout, modification, suppression, recherche et export des étudiants."),
    Section("enseignants", "Enseignants", "Gestion des enseignants", "Gestion du personnel enseignant", ft.Icons.BADGE_OUTLINED, "Gestion",
            perimetre="Profils des enseignants et consultation de leur emploi du temps."),
    Section("listes", "Listes", "Gestion des listes", "Gestion des listes d'étudiants", ft.Icons.LIST_ALT_OUTLINED, "Gestion",
            perimetre="Création des listes d'étudiants et gestion de leurs membres."),
    Section("emplois_du_temps", "Emplois du temps", "Gestion des emplois du temps", "Planification des cours, TDs et TPs pour les enseignants",
            ft.Icons.CALENDAR_MONTH_OUTLINED, "Organisation", perimetre="Planification des séances avec contrôle des conflits de salle."),
    Section("matieres", "Matières", "Gestion des matières", "Ajouter, modifier et gérer les modules académiques", ft.Icons.MENU_BOOK_OUTLINED, "Organisation",
            perimetre="Ajout, modification, suppression et recherche des matières."),
    Section("salles", "Salles", "Gestion des salles", "Ajouter, modifier et gérer les salles", ft.Icons.MEETING_ROOM_OUTLINED, "Organisation",
            perimetre="Ajout, modification, suppression et recherche des salles."),
    Section("niveaux_specialites", "Niveaux et spécialités", "Gestion des niveaux et spécialités", "Ajouter, modifier et gérer les niveaux et les spécialités",
            ft.Icons.ACCOUNT_TREE_OUTLINED, "Organisation", perimetre="Les deux écrans d'origine (niveaux, spécialités) réunis dans cette section."),
    Section("notifications", "Notifications", "Notifications", "Alertes absences enseignants et salles vides",
            ft.Icons.NOTIFICATIONS_OUTLINED, "Suivi & contrôle", perimetre="Alertes à traiter, traitement tracé."),
    Section("pv", "Procès-verbaux", "Procès-verbaux (PV)", "PV d'absence collective",
            ft.Icons.REPORT_PROBLEM_OUTLINED, "Suivi & contrôle", perimetre="Liste des PV, filtres et export."),
    Section("historique_corrections", "Corrections", "Historique des corrections", "Journal des modifications de présence",
            ft.Icons.HISTORY, "Suivi & contrôle", perimetre="Corrections faites par les enseignants."),
    Section("rapports", "Rapports", "Consultation des rapports", "Analyse et rapports des présences", ft.Icons.INSERT_CHART_OUTLINED, "Analyse",
            perimetre="Rapports de présence par matière et par liste, statistiques et détail par étudiant."),
    Section("parametres", "Paramètres", "Paramètres des seuils", "Seuils de retard, alertes et PV automatiques",
            ft.Icons.TUNE, "Configuration", perimetre="Durées des seuils de présence."),
    Section("profil", "Mon profil", "Mon profil", "Coordonnées et sécurité du compte",
            ft.Icons.PERSON_OUTLINE, "Configuration", perimetre="Coordonnées et mot de passe."),
)


_ECRANS_DE_SESSION = {"etudiants": ecran_etudiants, "enseignants": ecran_enseignants, "salles": ecran_salles,
                      "listes": ecran_groupes, "matieres": ecran_matieres,
                      "emplois_du_temps": ecran_emploi_du_temps,
                      "niveaux_specialites": ecran_niveaux_specialites, "rapports": ecran_rapports,
                      "notifications": ecran_notifications, "pv": ecran_pv,
                      "historique_corrections": ecran_corrections, "parametres": ecran_parametres, "profil": ecran_profil}


def sections_pour(contexte: ContexteResponsable) -> tuple[Section, ...]:
    """Menu de la session : ces écrans reçoivent le compte connecté."""
    return tuple(
        replace(s, fabrique=lambda page, naviguer, ecran=_ECRANS_DE_SESSION[s.cle]: ecran(page, contexte))
        if s.cle in _ECRANS_DE_SESSION else s
        for s in SECTIONS)

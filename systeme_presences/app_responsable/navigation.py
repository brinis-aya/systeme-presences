"""Sections de l'application Responsable (ordre du menu). Titres et sous-titres : ceux de la version Java.

Pour brancher un écran migré : renseigner `fabrique` de la section (fonction (page, naviguer) -> contrôle Flet).
"""
from __future__ import annotations

import flet as ft

from app_responsable.views.emplois_view import creer_emplois
from app_responsable.views.enseignants_view import creer_enseignants
from app_responsable.views.etudiants_view import creer_etudiants
from app_responsable.views.listes_view import creer_listes
from app_responsable.views.rapports_view import creer_rapports
from app_responsable.views.referentiel_view import creer_matieres, creer_niveaux_specialites, creer_salles
from app_responsable.views.tableau_de_bord_view import creer_tableau_de_bord
from commun.utils.navigation import Section

SECTIONS: tuple[Section, ...] = (
    Section("tableau_de_bord", "Tableau de bord", "Tableau de bord", "Vue d'ensemble du système", ft.Icons.DASHBOARD_OUTLINED,
            perimetre="Statistiques générales, cours en cours, salles libres et activité récente.", fabrique=creer_tableau_de_bord),
    Section("etudiants", "Étudiants", "Gestion des étudiants", "Inscription et gestion des étudiants", ft.Icons.SCHOOL_OUTLINED, "Gestion",
            perimetre="Ajout, modification, suppression, recherche et export des étudiants.", fabrique=creer_etudiants),
    Section("enseignants", "Enseignants", "Gestion des enseignants", "Gestion du personnel enseignant", ft.Icons.BADGE_OUTLINED, "Gestion",
            perimetre="Profils des enseignants et consultation de leur emploi du temps.", fabrique=creer_enseignants),
    Section("listes", "Listes", "Gestion des listes", "Gestion des listes d'étudiants", ft.Icons.LIST_ALT_OUTLINED, "Gestion",
            perimetre="Création des listes d'étudiants et gestion de leurs membres.", fabrique=creer_listes),
    Section("emplois_du_temps", "Emplois du temps", "Gestion des emplois du temps", "Planification des cours, TDs et TPs pour les enseignants",
            ft.Icons.CALENDAR_MONTH_OUTLINED, "Organisation", perimetre="Planification des séances avec contrôle des conflits de salle.", fabrique=creer_emplois),
    Section("matieres", "Matières", "Gestion des matières", "Ajouter, modifier et gérer les modules académiques", ft.Icons.MENU_BOOK_OUTLINED, "Organisation",
            perimetre="Ajout, modification, suppression et recherche des matières.", fabrique=creer_matieres),
    Section("salles", "Salles", "Gestion des salles", "Ajouter, modifier et gérer les salles", ft.Icons.MEETING_ROOM_OUTLINED, "Organisation",
            perimetre="Ajout, modification, suppression et recherche des salles.", fabrique=creer_salles),
    Section("niveaux_specialites", "Niveaux et spécialités", "Gestion des niveaux et spécialités", "Ajouter, modifier et gérer les niveaux et les spécialités",
            ft.Icons.ACCOUNT_TREE_OUTLINED, "Organisation", perimetre="Les deux écrans d'origine (niveaux, spécialités) réunis dans cette section.", fabrique=creer_niveaux_specialites),
    Section("rapports", "Rapports", "Consultation des rapports", "Analyse et rapports des présences", ft.Icons.INSERT_CHART_OUTLINED, "Analyse",
            perimetre="Rapports de présence par matière et par liste, statistiques et détail par étudiant.", fabrique=creer_rapports),
)

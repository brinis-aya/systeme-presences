"""Sections de l'application Administrateur (ordre du menu), d'après les cas d'utilisation UC20 à UC29 et UC03.

Chaque écran reçoit (page, contexte) ; `sections_pour` branche les écrans sur le contexte de la session.
"""
from __future__ import annotations

import dataclasses
from typing import Callable

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.views import agents_badges, consultation, organisation, utilisateurs
from commun.utils.navigation import Section

SECTIONS: tuple[Section, ...] = (
    Section("utilisateurs", "Utilisateurs", "Gestion des utilisateurs", "Comptes des étudiants, enseignants et responsables",
            ft.Icons.PEOPLE_OUTLINE, "Comptes", perimetre="UC20 : créer, consulter, modifier et supprimer les comptes."),
    Section("agents", "Agents de service", "Agents de service", "Agents qui badgent sans compte sur la plateforme",
            ft.Icons.ENGINEERING_OUTLINED, "Comptes", perimetre="UC21 : agents, import CSV/Excel, export."),
    Section("badges", "Badges", "Gestion des badges", "Associer, désactiver et remplacer les badges RFID",
            ft.Icons.CONTACTLESS_OUTLINED, "Comptes", perimetre="UC22, UC23 : badges des étudiants, enseignants et agents."),
    Section("salles", "Salles", "Gestion des salles", "Salles et points de contrôle associés",
            ft.Icons.MEETING_ROOM_OUTLINED, "Organisation", perimetre="UC24 : salles (amphithéâtre, TD, TP)."),
    Section("points_controle", "Points de contrôle", "Points de contrôle", "Boîtiers IoT installés à l'entrée des salles",
            ft.Icons.SENSOR_DOOR_OUTLINED, "Organisation", perimetre="UC25 : enregistrement, activation, clé d'équipement."),
    Section("niveaux", "Niveaux", "Gestion des niveaux", "Niveaux d'études du département",
            ft.Icons.STAIRS_OUTLINED, "Organisation", perimetre="UC26 : niveaux, import CSV/Excel, export."),
    Section("specialites", "Spécialités", "Gestion des spécialités", "Spécialités proposées par le département",
            ft.Icons.ACCOUNT_TREE_OUTLINED, "Organisation", perimetre="UC27 : spécialités, export."),
    Section("emplois_du_temps", "Emplois du temps", "Emplois du temps", "Consultation et import des emplois du temps",
            ft.Icons.CALENDAR_MONTH_OUTLINED, "Organisation", perimetre="UC28 : consultation filtrée, import, export."),
    Section("journal_acces", "Journal des accès", "Journal des accès", "Toutes les tentatives d'entrée en salle (lecture seule)",
            ft.Icons.RECEIPT_LONG_OUTLINED, "Traçabilité", perimetre="UC29 : filtres par salle, date ou personne."),
    Section("historique", "Historique", "Historique", "Corrections de présence et actions d'administration (lecture seule)",
            ft.Icons.HISTORY, "Traçabilité", perimetre="UC03, EF-33 : historique des corrections et des actions."),
)

# clé de section -> écran (page, contexte) -> contrôle
ECRANS: dict[str, Callable[[ft.Page, ContexteAdmin], ft.Control]] = {
    "utilisateurs": utilisateurs.ecran_utilisateurs,
    "agents": agents_badges.ecran_agents,
    "badges": agents_badges.ecran_badges,
    "salles": organisation.ecran_salles,
    "points_controle": organisation.ecran_points,
    "niveaux": organisation.ecran_niveaux,
    "specialites": organisation.ecran_specialites,
    "emplois_du_temps": consultation.ecran_emplois_du_temps,
    "journal_acces": consultation.ecran_journal,
    "historique": consultation.ecran_historique,
}


def sections_pour(contexte: ContexteAdmin) -> tuple[Section, ...]:
    def brancher(ecran):
        def fabrique(page, naviguer):
            contexte.toucher()                 # changer de section compte comme une activité (ES-05)
            return ecran(page, contexte)
        return fabrique
    return tuple(dataclasses.replace(s, fabrique=brancher(ECRANS[s.cle])) if s.cle in ECRANS else s for s in SECTIONS)

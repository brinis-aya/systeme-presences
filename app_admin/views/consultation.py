"""Écrans en lecture seule : Emplois du temps (UC28, + import), Journal des accès (UC29), Historique (UC03, EF-33)."""
from __future__ import annotations

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.services.consultation_service import DECISIONS, ConsultationService
from app_admin.services.emploi_du_temps_service import COLONNES, EmploiDuTempsService
from app_admin.views.ecran_liste import Colonne, ConfigImport, ConfigListe, EcranListe, EcranOnglets, Filtre


def liste_emplois_du_temps(page, ctx: ContexteAdmin, service: EmploiDuTempsService | None = None) -> EcranListe:
    s, a = service or EmploiDuTempsService(), ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Emplois du temps",
        colonnes=(Colonne("date", "Date"), Colonne("jour", "Jour"), Colonne("horaire", "Horaire"), Colonne("matiere", "Matière"), Colonne("type", "Type"),
                  Colonne("enseignant", "Enseignant"), Colonne("groupe", "Groupes"), Colonne("salle", "Salle"), Colonne("etat", "État")),
        charger=lambda f: s.lister(f["groupe"], f["enseignant"], f["salle"], f["du"], f["au"]),
        filtres=(Filtre("groupe", "Groupe", lambda: s.choix("groupe"), largeur=200),
                 Filtre("enseignant", "Enseignant", lambda: s.choix("enseignant"), largeur=220),
                 Filtre("salle", "Salle", lambda: s.choix("salle"), largeur=150), Filtre("du", "Du", aide="JJ/MM/AAAA", largeur=140),
                 Filtre("au", "Au", aide="JJ/MM/AAAA", largeur=140)),
        importer=ConfigImport(s.analyser_import, lambda ap: s.importer(a, ap), COLONNES),
        recherche=None, vide="Aucune séance",
    ))


def liste_journal(page, ctx: ContexteAdmin, service: ConsultationService | None = None) -> EcranListe:
    s = service or ConsultationService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Journal des accès",
        colonnes=(Colonne("date", "Date"), Colonne("heure", "Heure"), Colonne("personne", "Personne"), Colonne("type_personne", "Type"),
                  Colonne("uid", "UID"), Colonne("salle", "Salle"), Colonne("point", "Point de contrôle"), Colonne("decision", "Décision"), Colonne("motif", "Motif")),
        charger=lambda f: s.journal(f["salle"], f["du"], f["au"], f["texte"], f["decision"]),
        filtres=(Filtre("salle", "Salle", s.salles_du_journal, largeur=150), Filtre("du", "Du", aide="JJ/MM/AAAA", largeur=140),
                 Filtre("au", "Au", aide="JJ/MM/AAAA", largeur=140), Filtre("decision", "Décision", lambda: list(DECISIONS.items()), largeur=150)),
        recherche="Personne ou UID...", exporter=False, vide="Aucun résultat",
    ))


def liste_corrections(page, ctx: ContexteAdmin, s: ConsultationService) -> EcranListe:
    return EcranListe(page, ctx, ConfigListe(
        nom="Historique des corrections",
        colonnes=(Colonne("horodatage", "Date"), Colonne("auteur", "Auteur"), Colonne("seance", "Séance"), Colonne("date_seance", "Jour de la séance"),
                  Colonne("etudiant", "Étudiant"), Colonne("ancien_statut", "Ancien statut"), Colonne("nouveau_statut", "Nouveau statut"),
                  Colonne("motif", "Motif")),
        charger=lambda f: s.corrections(f["enseignant"], f["texte"], f["date"]),
        filtres=(Filtre("enseignant", "Enseignant", s.enseignants, largeur=220), Filtre("date", "Date", aide="JJ/MM/AAAA", largeur=140)),
        recherche="Séance...", exporter=False, vide="Aucun résultat",
    ))


def liste_actions(page, ctx: ContexteAdmin, s: ConsultationService) -> EcranListe:
    return EcranListe(page, ctx, ConfigListe(
        nom="Historique des actions",
        colonnes=(Colonne("horodatage", "Date"), Colonne("acteur", "Auteur"), Colonne("role", "Rôle"), Colonne("action", "Action"),
                  Colonne("detail", "Détail")),
        charger=lambda f: s.actions(f["texte"], f["date"]),
        filtres=(Filtre("date", "Date", aide="JJ/MM/AAAA", largeur=140),),
        recherche="Auteur, action, détail...", exporter=False, vide="Aucun résultat",
    ))


def EcranHistorique(page, ctx: ContexteAdmin, service: ConsultationService | None = None) -> EcranOnglets:
    s = service or ConsultationService()
    return EcranOnglets(page, ctx, (
        ("corrections", "Corrections de présence", ft.Icons.FACT_CHECK_OUTLINED, lambda: liste_corrections(page, ctx, s)),
        ("actions", "Actions d'administration", ft.Icons.ADMIN_PANEL_SETTINGS_OUTLINED, lambda: liste_actions(page, ctx, s)),
    ))


def ecran_emplois_du_temps(page, ctx) -> ft.Control:
    return liste_emplois_du_temps(page, ctx).construire()


def ecran_journal(page, ctx) -> ft.Control:
    return liste_journal(page, ctx).construire()


def ecran_historique(page, ctx) -> ft.Control:
    return EcranHistorique(page, ctx).construire()

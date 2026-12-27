"""Écrans de consultation (lecture seule) : étudiants, enseignants, salles."""
from __future__ import annotations

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.consultation_service import ConsultationService
from app_responsable.views.aide import informer, tableau
from commun.utils.ecran_liste import Action, Colonne, ConfigListe, EcranListe

LIBELLE_STATUT = {"PRESENT": "Présent", "EN_RETARD": "En retard", "ABSENT": "Absent",
                  "SORTIE_NON_BADGEE": "Sortie non badgée"}


def _historique(page: ft.Page, service: ConsultationService, etudiant: dict) -> None:
    lignes = [(h["date"], h["matiere"], LIBELLE_STATUT.get(h["statut"], h["statut"]))
              for h in service.historique_etudiant(int(etudiant["id"]))]
    contenu = tableau(("Date", "Matière", "Statut"), lignes) if lignes else ft.Text("Aucune présence enregistrée.")
    informer(page, f"Historique de {etudiant['prenom']} {etudiant['nom']}", ft.Container(width=520, content=contenu))


def ecran_etudiants(page: ft.Page, ctx: ContexteResponsable, service: ConsultationService | None = None) -> ft.Control:
    s = service or ConsultationService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Étudiants",
        colonnes=(Colonne("matricule", "Matricule"), Colonne("nom", "Nom"), Colonne("prenom", "Prénom"),
                  Colonne("niveau", "Niveau"), Colonne("specialite", "Spécialité"), Colonne("groupes", "Groupes"),
                  Colonne("presents", "Présents"), Colonne("absents", "Absents"), Colonne("taux", "Taux (%)")),
        charger=lambda filtres: s.etudiants(filtres.get("texte", "")),
        actions=(Action("Historique", ft.Icons.TIMELINE, lambda ligne: _historique(page, s, ligne)),),
        recherche="Rechercher par matricule ou nom...",
        vide="Aucun étudiant",
    )).construire()


def ecran_enseignants(page: ft.Page, ctx: ContexteResponsable, service: ConsultationService | None = None) -> ft.Control:
    s = service or ConsultationService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Enseignants",
        colonnes=(Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("email", "E-mail"),
                  Colonne("seances", "Séances"), Colonne("heures", "Heures / semaine"),
                  Colonne("matieres", "Matières"), Colonne("absences", "Absences signalées")),
        charger=lambda filtres: s.enseignants(filtres.get("texte", "")),
        recherche="Rechercher un enseignant...",
        vide="Aucun enseignant",
    )).construire()


def ecran_salles(page: ft.Page, ctx: ContexteResponsable, service: ConsultationService | None = None) -> ft.Control:
    s = service or ConsultationService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Salles",
        colonnes=(Colonne("nom", "Salle"), Colonne("type", "Type"), Colonne("seances", "Séances"),
                  Colonne("heures", "Heures / semaine"), Colonne("occupation", "Occupation (%)"),
                  Colonne("statut", "Disponibilité"), Colonne("cours", "Cours en cours")),
        charger=lambda filtres: s.salles(filtres.get("texte", "")),
        recherche="Rechercher une salle...",
        vide="Aucune salle",
    )).construire()

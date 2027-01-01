"""Écrans de suivi et contrôle : notifications (traitement tracé), procès-verbaux, historique des corrections."""
from __future__ import annotations

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.suivi_service import FILTRES_NOTIFICATIONS, SuiviService
from app_responsable.views.aide import informer
from commun.utils.composants import bouton_secondaire
from commun.utils.ecran_liste import Action, Colonne, ConfigListe, EcranListe, Filtre
from commun.utils.theme import Couleurs, Espaces


class EcranNotifications:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: SuiviService):
        self._page, self._ctx, self._service = page, ctx, service
        self._liste = EcranListe(page, ctx, ConfigListe(
            nom="Notifications",
            colonnes=(Colonne("horodatage", "Reçue le"), Colonne("type_libelle", "Type"), Colonne("date_seance", "Date"),
                      Colonne("matiere", "Séance"), Colonne("enseignant", "Enseignant"), Colonne("salle", "Salle"),
                      Colonne("message", "Message"), Colonne("statut", "Statut")),
            charger=lambda filtres: service.notifications(filtres.get("filtre") or "toutes"),
            actions=(Action("Marquer traitée", ft.Icons.CHECK_CIRCLE_OUTLINE,
                            lambda ligne: self._service.traiter(self._ctx.compte, ligne),
                            visible=lambda ligne: not ligne["lue"]),),
            filtres=(Filtre("filtre", "Affichage", lambda: list(FILTRES_NOTIFICATIONS), largeur=220),),
            recherche=None,
            vide="Aucune notification",
            boutons=(lambda: ft.IconButton(
                ft.Icons.DONE_ALL, icon_color=Couleurs.PRIMAIRE, tooltip="Tout marquer comme traité",
                key="bouton-tout-traiter", on_click=self._tout,
                style=ft.ButtonStyle(bgcolor=Couleurs.CARTE, shape=ft.RoundedRectangleBorder(radius=12),
                                     side=ft.BorderSide(1, Couleurs.BORDURE), padding=12)),),
        ))
        self._conteneur = ft.Column(expand=True, spacing=Espaces.M, controls=[self._liste.construire()])

    def construire(self) -> ft.Control:
        return self._conteneur

    def _tout(self, e=None) -> None:
        message = self._service.tout_traiter(self._ctx.compte)
        self._liste.actualiser(mettre_a_jour=False)
        informer(self._page, "Notifications", ft.Text(message))


def ecran_notifications(page: ft.Page, ctx: ContexteResponsable, service: SuiviService | None = None) -> ft.Control:
    return EcranNotifications(page, ctx, service or SuiviService()).construire()


def ecran_pv(page: ft.Page, ctx: ContexteResponsable, service: SuiviService | None = None) -> ft.Control:
    s = service or SuiviService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Procès-verbaux d'absence",
        colonnes=(Colonne("numero", "N° PV"), Colonne("date_seance", "Date"), Colonne("seance", "Séance"),
                  Colonne("groupe", "Groupe"), Colonne("salle", "Salle"), Colonne("enseignant", "Enseignant"),
                  Colonne("effectif", "Effectif"), Colonne("horodatage", "Émis le")),
        charger=lambda filtres: s.pv(filtres.get("du", ""), filtres.get("au", ""), filtres.get("groupe", "")),
        filtres=(Filtre("du", "Du (AAAA-MM-JJ)", largeur=170), Filtre("au", "Au (AAAA-MM-JJ)", largeur=170),
                 Filtre("groupe", "Groupe", largeur=190)),
        recherche=None,
        vide="Aucun procès-verbal",
    )).construire()


def ecran_corrections(page: ft.Page, ctx: ContexteResponsable, service: SuiviService | None = None) -> ft.Control:
    s = service or SuiviService()
    return EcranListe(page, ctx, ConfigListe(
        nom="Historique des corrections",
        colonnes=(Colonne("horodatage", "Date"), Colonne("auteur", "Enseignant"), Colonne("seance", "Séance"),
                  Colonne("date_seance", "Date de séance"), Colonne("etudiant", "Étudiant"),
                  Colonne("ancien_statut", "Avant"), Colonne("nouveau_statut", "Après"), Colonne("motif", "Motif")),
        charger=lambda filtres: s.corrections(filtres.get("texte", "")),
        recherche="Rechercher (enseignant, étudiant, séance, motif)...",
        vide="Aucune correction enregistrée",
    )).construire()

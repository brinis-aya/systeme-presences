"""Tableau de bord de l'Enseignant : statistiques de présence de ses propres étudiants.

Même identité visuelle que le tableau de bord du Responsable (cartes, sections, graphiques partagés).
Affiche uniquement des données lues dans SQLite via le contrôleur ; actualisation toutes les 60 secondes.
"""
from __future__ import annotations

import asyncio

import flet as ft

from app_enseignant.controllers.tableau_de_bord_controller import TableauDeBordController, date_en_francais
from app_enseignant.models.tableau_de_bord import DonneesTableauDeBordEnseignant, EtudiantAbsences, SeanceAVenir
from commun.utils.composants import (
    ZoneVivante, afficher_bandeau, bandeau_message, carte_statistique, etat_vide, icone_teintee, pastille, section,
)
from commun.utils.graphiques import barres_horizontales, colonnes, jauge_presence
from commun.utils.theme import Couleurs, Espaces, Rayons

INTERVALLE_ACTUALISATION_S = 60
HAUTEUR_GRAPHIQUE = 215      # même hauteur pour les trois graphiques alignés

TYPES_DE_COURS = {   # icône et couleur par type (TD / TP / autres), comme chez le Responsable
    "TD": (ft.Icons.EDIT_OUTLINED, Couleurs.AVERTISSEMENT),
    "TP": (ft.Icons.COMPUTER_OUTLINED, Couleurs.SUCCES),
}


def _colonnes(*, xs=12, sm=None, lg=None, xl=None) -> dict:
    return {k: v for k, v in (("xs", xs), ("sm", sm), ("lg", lg), ("xl", xl)) if v is not None}


class TableauDeBordView:
    def __init__(self, page: ft.Page, controller: TableauDeBordController):
        self._page, self._controller = page, controller
        self._actif = False
        self._tache = None
        self._corps = ft.Column(spacing=Espaces.L, controls=[])
        self.racine = ZoneVivante(expand=True, on_monte=self._demarrer, on_demonte=self._arreter,
                                  content=ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[self._corps]))
        self.actualiser_sync()

    # ---------- chargement et actualisation -------------------------------------------------------
    def actualiser_sync(self) -> None:
        self._corps.controls = self._construire(self._controller.charger())

    async def _actualiser(self) -> None:
        resultat = await asyncio.to_thread(self._controller.charger)
        if self._actif:
            self._corps.controls = self._construire(resultat)
            self._page.update()

    def _demarrer(self) -> None:
        self._actif = True
        self._tache = self._page.run_task(self._boucle)

    def _arreter(self) -> None:
        self._actif = False
        if self._tache is not None:
            self._tache.cancel()
            self._tache = None

    async def _boucle(self) -> None:
        while self._actif:
            await asyncio.sleep(INTERVALLE_ACTUALISATION_S)
            if not self._actif:
                break
            await self._actualiser()

    # ---------- construction ------------------------------------------------------------------------------
    def _construire(self, resultat) -> list[ft.Control]:
        if resultat.donnees is None:
            bandeau = bandeau_message()
            afficher_bandeau(bandeau, resultat.erreur or "Erreur lors du chargement", succes=False)
            return [bandeau, etat_vide(ft.Icons.ERROR_OUTLINE, "Les statistiques sont indisponibles pour le moment")]
        d = resultat.donnees
        return [
            self._entete(d),
            self._cartes(d),
            ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                ft.Container(col=_colonnes(lg=7), content=self._section_seances(d)),
                ft.Container(col=_colonnes(lg=5), content=self._section_alertes(d)),
            ]),
            ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_matieres(d)),
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_evolution(d)),
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_presences(d)),
            ]),
            self._section_absents(d),
            self._pied(),
            ft.Container(height=Espaces.L),
        ]

    def _entete(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        return ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, color=Couleurs.PRIMAIRE, size=18),
            ft.Text(date_en_francais(d.instant), size=15, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE, key="date-du-jour"),
            ft.Container(expand=True),
            ft.Text(f"Mis à jour à {d.heure}", size=12, color=Couleurs.TEXTE_DOUX, key="heure-maj"),
        ])

    def _cartes(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        s = d.statistiques
        taux = f"{s.taux_presence}%" if s.taux_presence is not None else "—"
        detail_taux = f"Sur {s.total_presences} présence(s) enregistrée(s)" if s.total_presences else "Aucune présence enregistrée"
        cartes = [
            carte_statistique(ft.Icons.SCHOOL_OUTLINED, "Mes étudiants", str(s.etudiants), "Dans mes listes", Couleurs.PRIMAIRE, cle="carte-etudiants"),
            carte_statistique(ft.Icons.FACT_CHECK_OUTLINED, "Taux de présence", taux, detail_taux, Couleurs.SUCCES, cle="carte-taux"),
            carte_statistique(ft.Icons.CANCEL_OUTLINED, "Absences", str(s.absents), "Absences enregistrées", Couleurs.DANGER, cle="carte-absences"),
            carte_statistique(ft.Icons.EVENT_AVAILABLE_OUTLINED, "Séances réalisées", str(s.seances_realisees), "Rapports de présence saisis", Couleurs.INFO, cle="carte-seances"),
        ]
        return ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L,
                                controls=[ft.Container(col=_colonnes(sm=6, xl=3), content=c) for c in cartes])

    # ---------- sections ------------------------------------------------------------------------------------
    def _section_seances(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        if d.prochaines_seances:
            contenu = ft.Column(spacing=Espaces.M - 2, controls=[self._ligne_seance(s) for s in d.prochaines_seances])
        else:
            contenu = etat_vide(
    ft.Icons.EVENT_AVAILABLE_OUTLINED,
    "Aucune séance à venir",
    "Aucune séance future n’est enregistrée.",
)
        return section("Prochaines séances", ft.Icons.CALENDAR_MONTH_OUTLINED, contenu,
                       detail=f"{len(d.prochaines_seances)} à venir" if d.prochaines_seances else None,
                       couleur=Couleurs.PRIMAIRE, cle="section-seances")

    def _ligne_seance(self, s: SeanceAVenir) -> ft.Control:
        icone, couleur = TYPES_DE_COURS.get(s.type.upper(), (ft.Icons.AUTO_STORIES_OUTLINED, Couleurs.INFO))

        def detail(i, t):
            return ft.Row(spacing=5, tight=True, controls=[ft.Icon(i, size=14, color=Couleurs.TEXTE_DOUX), ft.Text(t, size=12, color=Couleurs.TEXTE_DOUX)])
        return ft.Container(
            border=ft.Border.all(1, Couleurs.BORDURE), border_radius=Rayons.MOYEN, padding=Espaces.M - 2, bgcolor=Couleurs.CARTE,
            content=ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                icone_teintee(icone, couleur, 44),
                ft.Column(spacing=6, expand=True, controls=[
                    ft.Text(f"{s.matiere} ({s.type})", size=14.5, weight=ft.FontWeight.BOLD, color=couleur),
                    ft.Row(spacing=Espaces.M, wrap=True, run_spacing=4, controls=[
                        detail(ft.Icons.CALENDAR_TODAY_OUTLINED, s.jour), detail(ft.Icons.SCHEDULE, f"{s.debut} - {s.fin}"),
                        detail(ft.Icons.PLACE_OUTLINED, f"Salle {s.salle}"), detail(ft.Icons.GROUPS_OUTLINED, s.classe)]),
                ]),
            ]))

    def _ligne_etudiant(self, e: EtudiantAbsences, couleur: str) -> ft.Control:
        return ft.Container(
            bgcolor=Couleurs.FOND, border=ft.Border.all(1, Couleurs.BORDURE), border_radius=Rayons.MOYEN,
            padding=ft.Padding.symmetric(horizontal=Espaces.M - 2, vertical=10),
            content=ft.Row(spacing=Espaces.M - 2, controls=[
                ft.Icon(ft.Icons.CANCEL, color=couleur, size=22),
                ft.Column(spacing=1, expand=True, controls=[
                    ft.Text(e.nom_complet, size=13.5, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE),
                    ft.Text(f"{e.absences} absence(s) sur {e.seances} séance(s) - Matricule {e.matricule}", size=12, color=Couleurs.TEXTE_DOUX)]),
                pastille(f"{e.taux_absence}%", couleur),
            ]))

    def _section_alertes(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        if d.alertes:
            contenu = ft.Column(spacing=Espaces.S, controls=[self._ligne_etudiant(e, Couleurs.DANGER) for e in d.alertes])
        else:
            contenu = etat_vide(ft.Icons.CHECK_CIRCLE_OUTLINE, "Aucun étudiant n'a atteint le seuil d'alerte", f"Seuil : {d.seuil_alerte} absences")
        return section("Alertes d'absences", ft.Icons.WARNING_AMBER_OUTLINED, contenu,
                       detail=f"{len(d.alertes)} étudiant(s)" if d.alertes else None,
                       couleur=Couleurs.DANGER if d.alertes else Couleurs.AVERTISSEMENT, cle="section-alertes")

    def _section_absents(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        if d.etudiants_plus_absents:
            contenu = ft.Column(spacing=Espaces.S, controls=[self._ligne_etudiant(e, Couleurs.AVERTISSEMENT) for e in d.etudiants_plus_absents])
        else:
            contenu = etat_vide(ft.Icons.INBOX_OUTLINED, "Aucune absence enregistrée")
        return section("Étudiants les plus absents", ft.Icons.PERSON_OFF_OUTLINED, contenu,
                       detail=f"{len(d.etudiants_plus_absents)} étudiant(s)" if d.etudiants_plus_absents else None,
                       couleur=Couleurs.AVERTISSEMENT, cle="section-absents")

    # ---------- graphiques (composants partagés de commun/utils/graphiques.py) ---------------------------
    def _graphique_matieres(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        return section("Présence par matière (%)", ft.Icons.AUTO_STORIES_OUTLINED,
                       barres_horizontales(d.presence_par_matiere, vide="Aucune présence enregistrée"),
                       couleur=Couleurs.PRIMAIRE, cle="graphique-matieres", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _graphique_evolution(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        return section("Évolution de la présence (%)", ft.Icons.INSERT_CHART_OUTLINED,
                       colonnes(d.evolution, vide="Aucune présence enregistrée"),
                       couleur=Couleurs.ACCENT, cle="graphique-evolution", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _graphique_presences(self, d: DonneesTableauDeBordEnseignant) -> ft.Control:
        return section("Présences", ft.Icons.FACT_CHECK_OUTLINED,
                       jauge_presence(d.statistiques.presents, d.statistiques.absents),
                       couleur=Couleurs.SUCCES, cle="graphique-presences", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _pied(self) -> ft.Control:
        return ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
            ft.Icon(ft.Icons.CIRCLE, size=10, color=Couleurs.SUCCES),
            ft.Text("Actualisation automatique activée", size=11.5, color=Couleurs.TEXTE_DOUX)])


def creer_tableau_de_bord(page: ft.Page, id_enseignant: int) -> ft.Control:
    """Fabrique du tableau de bord de l'enseignant connecté (à brancher sur la section « Tableau de bord »)."""
    return TableauDeBordView(page, TableauDeBordController(id_enseignant)).racine
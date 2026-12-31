"""Tableau de bord du Responsable (équivalent de DashboardView.java).

Affiche uniquement des données lues dans SQLite via le contrôleur. L'écran se rafraîchit toutes les 60 secondes
tant qu'il est affiché (comme la synchronisation automatique de la version Java).
"""
from __future__ import annotations

import asyncio
from typing import Callable

import flet as ft

from app_responsable.controllers.tableau_de_bord_controller import (
    TableauDeBordController, date_en_francais, niveau_charge,
)
from commun.models.tableau_de_bord import CoursEnCours, DonneesTableauDeBord
from commun.utils.composants import (
    ZoneVivante, afficher_bandeau, bandeau_message, etat_vide, icone_teintee, pastille, section as _section, teinte,
)
from commun.utils import style_faculte as s
from commun.utils.graphiques import barres_horizontales, colonnes, jauge_presence
from commun.utils.theme import Couleurs, Espaces, Rayons

INTERVALLE_ACTUALISATION_S = 60
HAUTEUR_GRAPHIQUE = 215      # même hauteur pour les trois graphiques alignés

COULEUR_CHARGE = {"aucun": Couleurs.TEXTE_DOUX, "faible": Couleurs.INFO, "moyen": Couleurs.AVERTISSEMENT, "eleve": Couleurs.DANGER}
TYPES_DE_COURS = {   # icône et couleur par type (TD / TP / autres), comme en Java
    "TD": (ft.Icons.EDIT_OUTLINED, Couleurs.AVERTISSEMENT),
    "TP": (ft.Icons.COMPUTER_OUTLINED, Couleurs.SUCCES),
}
ACCES_RAPIDE = (   # (icône, titre, sous-titre Java, clé de section)
    (ft.Icons.SCHOOL_OUTLINED, "Étudiants", "Gérer les étudiants", "etudiants"),
    (ft.Icons.CALENDAR_MONTH_OUTLINED, "Emploi du Temps", "Planifier les cours", "emplois_du_temps"),
    (ft.Icons.LIST_ALT_OUTLINED, "Listes", "Gérer les listes", "listes"),
    (ft.Icons.BADGE_OUTLINED, "Enseignants", "Gérer les enseignants", "enseignants"),
    (ft.Icons.INSERT_CHART_OUTLINED, "Rapports", "Consulter les rapports", "rapports"),
)


def _colonnes(*, xs=12, sm=None, lg=None, xl=None) -> dict:
    return {k: v for k, v in (("xs", xs), ("sm", sm), ("lg", lg), ("xl", xl)) if v is not None}


def _au_theme(carte: ft.Container) -> ft.Container:
    carte.border, carte.border_radius, carte.shadow = ft.Border.all(1, s.BORD), 14, None
    return carte


def section(*args, **kwargs) -> ft.Container:
    return _au_theme(_section(*args, **kwargs))


def carte_statistique(icone, titre: str, valeur: str, detail: str, couleur: str, *, cle: str) -> ft.Container:
    """Mêmes informations qu'auparavant, présentées comme sur la maquette (pastille ronde colorée)."""
    return ft.Container(
        key=cle, bgcolor=s.CARTE, border_radius=14, padding=16, border=ft.Border.all(1, s.BORD),
        content=ft.Row(spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(width=56, height=56, border_radius=28, bgcolor=couleur, alignment=ft.Alignment.CENTER,
                         content=ft.Icon(icone, color=ft.Colors.WHITE, size=28)),
            ft.Column(spacing=0, expand=True, controls=[
                ft.Text(titre, size=12.5, color=s.DOUX, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(valeur, size=28, weight=ft.FontWeight.BOLD, color=s.ENCRE, no_wrap=True, key=f"{cle}-valeur"),
                ft.Text(detail, size=11.5, color=couleur, weight=ft.FontWeight.W_500, no_wrap=True,
                        overflow=ft.TextOverflow.ELLIPSIS)])]))


class TableauDeBordView:
    def __init__(self, page: ft.Page, controller: TableauDeBordController, naviguer: Callable[[str], None]):
        self._page, self._controller, self._naviguer = page, controller, naviguer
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
            ft.Row(controls=[ft.Image(src=s.image("banniere_batiment.png"), expand=True, fit=ft.BoxFit.FIT_WIDTH,
                                      border_radius=14)]),
            self._entete(d),
            self._cartes(d),
            ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                ft.Container(col=_colonnes(lg=7), content=self._section_cours(d)),
                ft.Container(col=_colonnes(lg=5), content=self._section_salles(d)),
            ]),
            ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_classes(d)),
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_jours(d)),
                ft.Container(col=_colonnes(sm=12, lg=4), content=self._graphique_presences(d)),
            ]),
            self._section_activite(d),
            self._acces_rapide(),
            self._pied(),
            ft.Container(height=Espaces.L),
        ]

    def _entete(self, d: DonneesTableauDeBord) -> ft.Control:
        return ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Icon(ft.Icons.CALENDAR_TODAY_OUTLINED, color=Couleurs.PRIMAIRE, size=18),
            ft.Text(date_en_francais(d.instant), size=15, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE, key="date-du-jour"),
            ft.Container(expand=True),
            ft.Text(f"Mis à jour à {d.heure}", size=12, color=Couleurs.TEXTE_DOUX, key="heure-maj"),
        ])

    def _cartes(self, d: DonneesTableauDeBord) -> ft.Control:
        s = d.statistiques
        nb_cours, couleur_cours = len(d.cours_en_cours), COULEUR_CHARGE[niveau_charge(len(d.cours_en_cours))]
        taux = f"{s.taux_presence}%" if s.taux_presence is not None else "—"
        detail_taux = f"Sur {s.total_presences} présence(s) enregistrée(s)" if s.total_presences else "Aucune présence enregistrée"

        def ligne(cartes, derniere_pleine=False, **cols):
            conteneurs = [ft.Container(col=_colonnes(**cols), content=c) for c in cartes]
            if derniere_pleine:
                conteneurs[-1].col = _colonnes(**{**cols, "sm": 12})
            return ft.ResponsiveRow(spacing=Espaces.L, run_spacing=Espaces.L, controls=conteneurs)

        haut = ligne([
            carte_statistique(ft.Icons.SCHOOL_OUTLINED, "Total étudiants", str(s.etudiants), "Inscrits", Couleurs.PRIMAIRE, cle="carte-etudiants"),
            carte_statistique(ft.Icons.BADGE_OUTLINED, "Total enseignants", str(s.enseignants), "Profils enregistrés", Couleurs.ACCENT, cle="carte-enseignants"),
            carte_statistique(ft.Icons.LIST_ALT_OUTLINED, "Total listes", str(s.listes), "Listes d'étudiants", Couleurs.INFO, cle="carte-listes"),
            carte_statistique(ft.Icons.CALENDAR_MONTH_OUTLINED, "Total séances", str(s.seances), "Emploi du temps", Couleurs.CIEL, cle="carte-seances"),
        ], sm=6, xl=3)
        bas = ligne([
            carte_statistique(ft.Icons.FACT_CHECK_OUTLINED, "Taux de présence", taux, detail_taux, Couleurs.SUCCES, cle="carte-taux"),
            carte_statistique(ft.Icons.PLAY_CIRCLE_OUTLINE, "Cours en cours", str(nb_cours), f"{d.jour} à {d.heure}", couleur_cours, cle="carte-cours"),
            carte_statistique(ft.Icons.MEETING_ROOM_OUTLINED, "Salles libres", f"{d.salles.nb_libres}/{d.salles.total}", f"Libres à {d.heure}", Couleurs.SUCCES if d.salles.nb_libres else Couleurs.AVERTISSEMENT, cle="carte-salles"),
        ], derniere_pleine=True, sm=6, lg=4)
        return ft.Column(spacing=Espaces.L, controls=[haut, bas])

    def _section_cours(self, d: DonneesTableauDeBord) -> ft.Control:
        if d.cours_en_cours:
            contenu = ft.Column(spacing=Espaces.M - 2, controls=[self._ligne_cours(c) for c in d.cours_en_cours])
        else:
            contenu = etat_vide(ft.Icons.EVENT_AVAILABLE_OUTLINED, "Aucun cours en cours actuellement", f"{d.jour} {d.heure}")
        return section("Cours en cours", ft.Icons.PLAY_CIRCLE_OUTLINE, contenu, detail=f"{len(d.cours_en_cours)} en session", cle="section-cours",
                       couleur=COULEUR_CHARGE[niveau_charge(len(d.cours_en_cours))] if d.cours_en_cours else Couleurs.PRIMAIRE)

    def _ligne_cours(self, c: CoursEnCours) -> ft.Control:
        icone, couleur = TYPES_DE_COURS.get(c.type.upper(), (ft.Icons.AUTO_STORIES_OUTLINED, Couleurs.INFO))

        def detail(i, t):
            return ft.Row(spacing=5, tight=True, controls=[ft.Icon(i, size=14, color=Couleurs.TEXTE_DOUX), ft.Text(t, size=12, color=Couleurs.TEXTE_DOUX)])
        return ft.Container(
            border=ft.Border.all(1, Couleurs.BORDURE), border_radius=Rayons.MOYEN, padding=Espaces.M - 2, bgcolor=Couleurs.CARTE,
            content=ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
                icone_teintee(icone, couleur, 44),
                ft.Column(spacing=6, expand=True, controls=[
                    ft.Text(f"{c.matiere} ({c.type})", size=14.5, weight=ft.FontWeight.BOLD, color=couleur),
                    ft.Row(spacing=Espaces.M, wrap=True, run_spacing=4, controls=[
                        detail(ft.Icons.SCHEDULE, f"{c.debut} - {c.fin}"), detail(ft.Icons.PLACE_OUTLINED, f"Salle {c.salle}"),
                        detail(ft.Icons.GROUPS_OUTLINED, c.classe), detail(ft.Icons.PERSON_OUTLINE, c.enseignant)]),
                ]),
            ]))

    def _section_salles(self, d: DonneesTableauDeBord) -> ft.Control:
        s = d.salles
        if s.total == 0:
            contenu = etat_vide(ft.Icons.MEETING_ROOM_OUTLINED, "Aucune salle enregistrée")
        elif not s.libres:
            contenu = etat_vide(ft.Icons.EVENT_BUSY_OUTLINED, "Toutes les salles sont occupées actuellement")
        else:
            contenu = ft.Column(spacing=Espaces.S, controls=[ft.Container(
                bgcolor=teinte(Couleurs.SUCCES, 0.07), border=ft.Border.all(1, teinte(Couleurs.SUCCES, 0.35)), border_radius=Rayons.MOYEN,
                padding=ft.Padding.symmetric(horizontal=Espaces.M - 2, vertical=10),
                content=ft.Row(spacing=10, controls=[ft.Icon(ft.Icons.CHECK_CIRCLE, color=Couleurs.SUCCES, size=20),
                                                     ft.Text(nom, size=13.5, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE, expand=True),
                                                     pastille("Libre", Couleurs.SUCCES)])) for nom in s.libres])
        return section(f"Salles libres ({s.nb_libres}/{s.total}) - {d.heure}", ft.Icons.MEETING_ROOM_OUTLINED, contenu, couleur=Couleurs.SUCCES, cle="section-salles")

    def _graphique_classes(self, d: DonneesTableauDeBord) -> ft.Control:
        return section("Étudiants par classe", ft.Icons.GROUPS_OUTLINED, barres_horizontales(d.etudiants_par_classe, vide="Aucun étudiant inscrit"), couleur=Couleurs.PRIMAIRE, cle="graphique-classes", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _graphique_jours(self, d: DonneesTableauDeBord) -> ft.Control:
        return section("Séances par jour", ft.Icons.CALENDAR_MONTH_OUTLINED, colonnes(d.seances_par_jour, vide="Aucune séance planifiée"), couleur=Couleurs.ACCENT, cle="graphique-jours", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _graphique_presences(self, d: DonneesTableauDeBord) -> ft.Control:
        return section("Présences", ft.Icons.FACT_CHECK_OUTLINED, jauge_presence(d.statistiques.presents, d.statistiques.absents), couleur=Couleurs.SUCCES, cle="graphique-presences", hauteur_contenu=HAUTEUR_GRAPHIQUE)

    def _section_activite(self, d: DonneesTableauDeBord) -> ft.Control:
        if not d.activites:
            contenu = etat_vide(ft.Icons.INBOX_OUTLINED, "Aucune activité récente")
        else:
            contenu = ft.Column(spacing=Espaces.S, controls=[ft.Container(
                bgcolor=Couleurs.FOND, border=ft.Border.all(1, Couleurs.BORDURE), border_radius=Rayons.MOYEN, padding=ft.Padding.symmetric(horizontal=Espaces.M - 2, vertical=10),
                content=ft.Row(spacing=Espaces.M - 2, controls=[
                    ft.Icon(ft.Icons.CHECK_CIRCLE if a.present else ft.Icons.CANCEL, color=Couleurs.SUCCES if a.present else Couleurs.DANGER, size=22),
                    ft.Column(spacing=1, expand=True, controls=[
                        ft.Text(a.etudiant, size=13.5, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE),
                        ft.Text(f"{'Présent' if a.present else 'Absent'} - {a.matiere} - {a.date}", size=12, color=Couleurs.TEXTE_DOUX)]),
                ])) for a in d.activites])
        return section("Activité récente", ft.Icons.HISTORY, contenu, detail=f"{len(d.activites)} dernière(s)" if d.activites else None, couleur=Couleurs.PRIMAIRE, cle="section-activite")

    def _acces_rapide(self) -> ft.Control:
        def carte(icone, titre, sous_titre, cle):
            return ft.Container(
                col=_colonnes(sm=6, lg=4), key=f"acces-{cle}", on_click=lambda e, c=cle: self._naviguer(c), ink=True,
                bgcolor=s.PALE, border_radius=12, padding=Espaces.M,
                content=ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Icon(icone, color=s.VIOLET, size=30),
                    ft.Column(spacing=1, expand=True, controls=[ft.Text(titre, size=14, weight=ft.FontWeight.BOLD, color=s.ENCRE),
                                                                ft.Text(sous_titre, size=12, color=s.DOUX)]),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=s.DOUX)]))
        return ft.Container(bgcolor=s.VIOLET_FONCE, border_radius=14, padding=Espaces.M, content=ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=8, controls=[ft.Icon(ft.Icons.BOLT, color=ft.Colors.WHITE, size=20),
                                        ft.Text("Accès rapide", size=17, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)]),
            ft.ResponsiveRow(spacing=Espaces.M, run_spacing=Espaces.M, controls=[carte(*a) for a in ACCES_RAPIDE])]))

    def _pied(self) -> ft.Control:
        return ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8, controls=[
            ft.Icon(ft.Icons.CIRCLE, size=10, color=Couleurs.SUCCES),
            ft.Text("Synchronisation automatique activée", size=11.5, color=Couleurs.TEXTE_DOUX)])


def creer_tableau_de_bord(page: ft.Page, naviguer: Callable[[str], None]) -> ft.Control:
    """Fabrique branchée sur la section « Tableau de bord » (voir app_responsable/navigation.py)."""
    return TableauDeBordView(page, TableauDeBordController(), naviguer).racine

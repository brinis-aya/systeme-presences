"""Accueil de l'Enseignant selon la maquette ; uniquement des données lues dans la base.

Actualisation toutes les 60 secondes.
"""
from __future__ import annotations

import asyncio
import math
from datetime import date, datetime, timedelta
from typing import Callable

import flet as ft
import flet.canvas as cv

from app_enseignant.controllers.tableau_de_bord_controller import TableauDeBordController
from app_enseignant.repositories.accueil_repository import AccueilRepository
from app_enseignant.views import style as s
from commun.utils.composants import ZoneVivante, afficher_bandeau, bandeau_message

INTERVALLE_ACTUALISATION_S = 60
JOURS = ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim")
JOURS_LONGS = ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
PERIODES = {"semaine": "Cette semaine", "mois": "Ce mois", "tout": "Depuis le début"}
# (libellé, icône, section ouverte) : les six accès, tous vers des écrans existants
ACCES = (("Saisir\nles présences", ft.Icons.CHECK_CIRCLE_OUTLINE, "saisie_presence"),
         ("Consulter\nmes étudiants", ft.Icons.GROUPS, "etudiants"),
         ("Mon emploi\ndu temps", ft.Icons.CALENDAR_MONTH, "emploi_du_temps"),
         ("Exporter\nles présences", ft.Icons.DOWNLOAD, "saisie_presence"),
         ("Exporter l'emploi\ndu temps", ft.Icons.FILE_DOWNLOAD_OUTLINED, "emploi_du_temps"),
         ("Mon profil", ft.Icons.PERSON, "profil"))


def _col(**parts) -> dict:
    return {"xs": 12, **parts}


def _carte(contenu: ft.Control, *, hauteur: int | None = None, fond: str = s.CARTE, cle: str | None = None) -> ft.Container:
    return ft.Container(key=cle, content=contenu, height=hauteur, bgcolor=fond, padding=16, border_radius=14,
                        border=ft.Border.all(1, s.BORD))


def _texte(valeur: str, taille: float = 13, couleur: str = s.ENCRE, gras: bool = False, **options) -> ft.Text:
    return ft.Text(valeur, size=taille, color=couleur, weight=ft.FontWeight.BOLD if gras else None, **options)


class TableauDeBordView:
    def __init__(self, page: ft.Page, controller: TableauDeBordController, id_enseignant: int,
                 naviguer: Callable[[str], None] | None = None, accueil: AccueilRepository | None = None):
        self._page, self._controller = page, controller
        self._id, self._naviguer = id_enseignant, naviguer or (lambda cle: None)
        self._accueil = accueil or AccueilRepository()
        self.periode = "semaine"
        self._actif, self._tache = False, None
        self._corps = ft.Column(spacing=14, controls=[])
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

    def choisir_periode(self, periode: str) -> None:
        self.periode = periode
        self.actualiser_sync()
        self._page.update()

    # ---------- construction ----------------------------------------------------------------------
    def _construire(self, resultat) -> list[ft.Control]:
        if resultat.donnees is None:
            bandeau = bandeau_message()
            afficher_bandeau(bandeau, resultat.erreur or "Erreur lors du chargement", succes=False)
            return [bandeau]
        d = resultat.donnees
        jour = d.instant.date()

        def rangee(*elements: tuple[dict, ft.Control]) -> ft.Control:
            return ft.ResponsiveRow(spacing=14, run_spacing=14,
                                    controls=[ft.Container(col=c, content=x) for c, x in elements])

        return [
            ft.Row(controls=[ft.Image(src=s.image("banniere.png"), expand=True, fit=ft.BoxFit.FIT_WIDTH,
                                      border_radius=14)]),
            self._indicateurs(d, jour),
            rangee((_col(md=12, lg=4), self._emploi(jour)), (_col(md=6, lg=4), self._acces()),
                   (_col(md=6, lg=4), self._statistiques(jour))),
            rangee((_col(lg=6), self._prochaines(d)), (_col(lg=6), self._activite(d.instant))),
            rangee((_col(lg=6), self._absences("Alertes d'absences", d.alertes, f"Aucun étudiant n'a atteint "
                    f"{d.seuil_alerte} absences", "section-alertes")),
                   (_col(lg=6), self._absences("Étudiants les plus absents", d.etudiants_plus_absents,
                                               "Aucune absence enregistrée", "section-absents"))),
            ft.Container(height=8),
        ]

    def _indicateurs(self, d, jour: date) -> ft.Control:
        plus = self._accueil.indicateurs(self._id, jour)
        st = d.statistiques
        cartes = (("carte-etudiants", ft.Icons.GROUPS, "#8B6CEB", str(st.etudiants), "Étudiants"),
                  ("carte-seances", ft.Icons.CALENDAR_MONTH, s.BLEU, str(plus["seances_mois"]), "Séances ce mois"),
                  ("carte-taux", ft.Icons.CHECK_CIRCLE, s.VERT,
                   f"{st.taux_presence}%" if st.taux_presence is not None else "—", "Taux de présence"),
                  ("carte-presents", ft.Icons.BAR_CHART, s.ORANGE, str(plus["presents_jour"]), "Présences aujourd'hui"))
        return ft.ResponsiveRow(spacing=14, run_spacing=14, controls=[
            ft.Container(col=_col(sm=6, lg=3), content=_carte(ft.Row(spacing=16, controls=[
                ft.Container(width=56, height=56, border_radius=28, bgcolor=couleur, alignment=ft.Alignment.CENTER,
                             content=ft.Icon(icone, color=ft.Colors.WHITE, size=28)),
                ft.Column(spacing=0, expand=True, controls=[
                    _texte(valeur, 28, gras=True, key=f"{cle}-valeur"), _texte(libelle, 13)])]),
                cle=cle, hauteur=100))
            for cle, icone, couleur, valeur, libelle in cartes])

    def _titre(self, icone, titre: str, section: str | None = None) -> ft.Control:
        controles = [ft.Icon(icone, color=s.VIOLET, size=22), _texte(titre, 16, gras=True, expand=True)]
        if section:
            controles.append(ft.Container(
                bgcolor=s.PALE, border_radius=12, padding=ft.Padding.symmetric(horizontal=12, vertical=5), ink=True,
                on_click=lambda e: self._naviguer(section), content=ft.Row(tight=True, spacing=4, controls=[
                    _texte("Voir tout", 12, s.VIOLET_FONCE, True),
                    ft.Icon(ft.Icons.ARROW_FORWARD, size=14, color=s.VIOLET_FONCE)])))
        return ft.Row(spacing=10, controls=controles)

    def _emploi(self, jour: date) -> ft.Control:
        seances = self._accueil.seances_du(self._id, jour)
        lignes: list[ft.Control] = []
        if seances:
            quand = date.fromisoformat(seances[0]["date"])
            if quand != jour:
                lignes.append(_texte(f"Prochain jour : {JOURS_LONGS[quand.weekday()]} {quand:%d/%m}", 12, s.DOUX))
        else:
            lignes.append(_texte("Aucune séance à venir", 13, s.DOUX))
        for x in seances:
            lignes.append(ft.Row(spacing=10, controls=[
                ft.Container(bgcolor=s.PALE, border_radius=8, padding=ft.Padding.symmetric(horizontal=8, vertical=10),
                             content=_texte(f"{x['debut']} – {x['fin']}", 11.5, gras=True)),
                ft.Column(spacing=1, expand=True, controls=[
                    _texte(x["matiere"], 12.5, gras=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    _texte(x["groupe"] or "—", 12, s.DOUX)]),
                ft.Container(bgcolor=s.PALE, border_radius=8, padding=6,
                             content=_texte(f"Salle {x['salle']}", 11, gras=True))]))
        return _carte(ft.Column(spacing=10, controls=[
            self._titre(ft.Icons.CALENDAR_MONTH, "Mon Emploi du Temps", "emploi_du_temps"),
            ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=10, controls=lignes)]),
            hauteur=300, cle="section-emploi")

    def _acces(self) -> ft.Control:
        def tuile(libelle: str, icone, section: str) -> ft.Control:
            return ft.Container(
                expand=True, height=106, bgcolor=s.PALE, border_radius=12, ink=True, padding=6,
                alignment=ft.Alignment.CENTER, on_click=lambda e: self._naviguer(section), key=f"acces-{libelle}",
                content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                  alignment=ft.MainAxisAlignment.CENTER, spacing=4, controls=[
                                      ft.Icon(icone, color=s.VIOLET, size=30),
                                      _texte(libelle, 12, gras=True, text_align=ft.TextAlign.CENTER)]))

        return _carte(ft.Column(spacing=10, controls=[
            ft.Row(spacing=8, controls=[ft.Icon(ft.Icons.BOLT, color=ft.Colors.WHITE),
                                        _texte("Actions Rapides", 16, ft.Colors.WHITE, True)]),
            ft.Row(spacing=8, controls=[tuile(*a) for a in ACCES[:3]]),
            ft.Row(spacing=8, controls=[tuile(*a) for a in ACCES[3:]])]),
            hauteur=300, fond=s.VIOLET_FONCE, cle="section-acces")

    def _statistiques(self, jour: date) -> ft.Control:
        depuis = {"semaine": jour - timedelta(days=(jour.weekday() + 1) % 7), "mois": jour.replace(day=1),
                  "tout": None}[self.periode]
        r = self._accueil.repartition(self._id, depuis.isoformat() if depuis else "")
        total = r["presents"] + r["retards"] + r["absents"]
        parts = [("Présents", r["presents"], s.VERT), ("En retard", r["retards"], s.ORANGE),
                 ("Absents", r["absents"], s.ROUGE)]

        def pourcent(n: int) -> str:
            return f"{round(100 * n / total)}%" if total else "—"

        trait = lambda couleur: ft.Paint(style=ft.PaintingStyle.STROKE, stroke_width=14, color=couleur)
        arcs, angle = [cv.Arc(8, 8, 104, 104, 0, 2 * math.pi, paint=trait(s.PALE))], -math.pi / 2
        for _, n, couleur in parts:
            if n:
                balayage = 2 * math.pi * n / total
                arcs.append(cv.Arc(8, 8, 104, 104, angle, balayage, paint=trait(couleur)))
                angle += balayage
        anneau = ft.Stack(width=120, height=120, controls=[
            cv.Canvas(width=120, height=120, shapes=arcs),
            ft.Container(width=120, height=120, alignment=ft.Alignment.CENTER, content=ft.Column(
                tight=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    _texte(pourcent(r["presents"] + r["retards"]), 22, gras=True), _texte("Présence", 11, s.DOUX)]))])
        legende = ft.Column(expand=True, spacing=10, controls=[
            ft.Row(controls=[ft.Container(width=11, height=11, border_radius=6, bgcolor=c), _texte(nom, 12.5, expand=True),
                             _texte(pourcent(n), 12.5, gras=True)]) for nom, n, c in parts])
        jours = self._accueil.tendance(self._id, jour)
        barres = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.END,
                        controls=[ft.Column(spacing=2, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[ft.Container(width=14, height=3 + 0.3 * (taux or 0), border_radius=4,
                                                                   bgcolor=s.VIOLET if taux is not None else s.BORD,
                                                                   tooltip=f"{taux} %" if taux is not None else "Aucune donnée"),
                                                      _texte(JOURS[j.weekday()], 10.5, s.DOUX)])
                                  for j, taux in jours])
        choix = ft.PopupMenuButton(
            content=ft.Container(border=ft.Border.all(1, s.BORD), border_radius=12,
                                 padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                                 content=ft.Row(tight=True, spacing=2, controls=[
                                     _texte(PERIODES[self.periode], 11.5),
                                     ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN, size=16, color=s.ENCRE)])),
            items=[ft.PopupMenuItem(content=libelle, on_click=lambda e, c=cle: self.choisir_periode(c))
                   for cle, libelle in PERIODES.items()])
        return _carte(ft.Column(spacing=8, controls=[
            ft.Row(controls=[ft.Icon(ft.Icons.BAR_CHART, color=s.VIOLET),
                             _texte("Statistiques", 16, gras=True, expand=True), choix]),
            ft.Row(spacing=16, controls=[anneau, legende]), barres]), hauteur=300, cle="section-statistiques")

    def _prochaines(self, d) -> ft.Control:
        lignes = [ft.Row(spacing=12, controls=[
            ft.Icon(ft.Icons.CIRCLE, size=12, color=s.VIOLET),
            ft.Column(spacing=0, expand=True, controls=[
                _texte(f"{x.jour} – {x.debut[:5]}", 13, gras=True),
                _texte(f"{x.matiere} – {x.classe} – salle {x.salle}", 12, s.DOUX, max_lines=1,
                       overflow=ft.TextOverflow.ELLIPSIS)])]) for x in d.prochaines_seances[:3]]
        return _carte(ft.Column(spacing=10, controls=[
            self._titre(ft.Icons.SCHEDULE, "Prochaines Séances", "emploi_du_temps"),
            *(lignes or [_texte("Aucune séance à venir", 13, s.DOUX)])]), hauteur=200, cle="section-seances")

    def _activite(self, instant: datetime) -> ft.Control:
        icones = {"correction": (ft.Icons.SETTINGS, s.VIOLET), "presence": (ft.Icons.CHECK_CIRCLE, s.VERT),
                  "action": (ft.Icons.INFO, s.BLEU)}

        def depuis(quand: str) -> str:
            try:
                secondes = (instant - datetime.fromisoformat(quand)).total_seconds()
            except ValueError:
                return ""
            if secondes < 3600:
                return f"Il y a {max(1, int(secondes // 60))} min"
            if secondes < 86400:
                return f"Il y a {int(secondes // 3600)} h"
            return f"Il y a {int(secondes // 86400)} j"

        lignes = [ft.Row(spacing=10, controls=[
            ft.Icon(icones[a["genre"]][0], color=icones[a["genre"]][1], size=20),
            _texte(a["texte"], 12.5, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            _texte(depuis(a["quand"]), 11.5, s.DOUX)]) for a in self._accueil.activite(self._id)]
        return _carte(ft.Column(spacing=12, controls=[
            self._titre(ft.Icons.LIST, "Activité Récente", "saisie_presence"),
            *(lignes or [_texte("Aucune activité enregistrée", 13, s.DOUX)])]), hauteur=200, cle="section-activite")

    def _absences(self, titre: str, etudiants, vide: str, cle: str) -> ft.Control:
        lignes = [ft.Row(controls=[
            _texte(e.nom_complet, 13, gras=True, expand=True), _texte(f"{e.absences} absence(s)", 12, s.DOUX),
            _texte(f"{e.taux_absence}%", 12.5, s.ROUGE, True)]) for e in etudiants]
        return _carte(ft.Column(spacing=8, controls=[
            self._titre(ft.Icons.WARNING_AMBER, titre), *(lignes or [_texte(vide, 13, s.DOUX)])]), cle=cle)


def creer_tableau_de_bord(page: ft.Page, id_enseignant: int,
                          naviguer: Callable[[str], None] | None = None) -> ft.Control:
    """Fabrique de l'accueil de l'enseignant connecté."""
    return TableauDeBordView(page, TableauDeBordController(id_enseignant), id_enseignant, naviguer).racine

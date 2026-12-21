"""Vue de l'emploi du temps de l'enseignant.

Même identité visuelle que le tableau de bord (cartes, pastilles, dégradé indigo/violet).
Le titre et le sous-titre sont affichés par la barre supérieure de la coque commune.
La logique est inchangée : séances chargées par le contrôleur, filtre par jour en mémoire.

Affichage :
  - « Tous » : grille hebdomadaire (jours en colonnes, créneaux horaires en lignes) ;
  - un jour  : liste de cartes de ce jour.
Les créneaux de la grille sont ceux des séances réellement enregistrées (aucune donnée inventée).

Export (boutons Excel / PDF en haut, à droite des pastilles) : ce qui est affiché est exporté,
c'est-à-dire la grille de la semaine avec « Tous », ou la liste du jour choisi.
"""

from __future__ import annotations

from datetime import datetime

import flet as ft

from app_enseignant.controllers.emploi_du_temps_controller import (
    EmploiDuTempsController,
)
from app_enseignant.models.emploi_du_temps import Seance
from commun.utils import export
from commun.utils.boutons_export import boutons_export
from commun.utils.composants import (
    afficher_bandeau,
    bandeau_message,
    etat_vide,
    masquer_bandeau,
    pastille,
    section,
    teinte,
)
from commun.utils.enregistrement import Telechargeur
from commun.utils.theme import Couleurs, Espaces, Rayons, degrade_marque


JOURS = [
    "Tous",
    "Dimanche",
    "Lundi",
    "Mardi",
    "Mercredi",
    "Jeudi",
    "Samedi",
]

JOURS_GRILLE = JOURS[1:]          # colonnes de la grille (sans « Tous »)

LARGEUR_COLONNE_HORAIRE = 104
HAUTEUR_CELLULE = 118
LARGEUR_JOUR_MIN = 150
LARGEUR_JOUR_MAX = 230
LARGEUR_JOUR_DEFAUT = 170
LARGEUR_SIDEBAR_DEPLIEE = 268     # valeurs de la coque commune (commun/utils/coque.py)
LARGEUR_SIDEBAR_REPLIEE = 76

ENTETES_JOUR = ("Horaire", "Matière", "Type", "Salle", "Groupe")

COULEURS_TYPES = {
    "COUR": Couleurs.PRIMAIRE,
    "TD": Couleurs.AVERTISSEMENT,
    "TP": Couleurs.SUCCES,
}


class EmploiDuTempsView:

    def __init__(self, page: ft.Page, id_enseignant: int):
        self.page = page
        self.id_enseignant = id_enseignant
        self.controller = EmploiDuTempsController(id_enseignant)
        self.fiche = None   # fiche de présence ouverte (None : on voit l'emploi du temps)

        self.seances = self.controller.charger_seances()
        self.jour_selectionne = "Tous"

        self.filtres = ft.Row(wrap=True, spacing=Espaces.S, run_spacing=Espaces.S, expand=True)
        self.zone_seances = ft.Column(
            spacing=Espaces.M,
            controls=[],
        )
        self.section_seances = ft.Container()
        self.bandeau = bandeau_message()
        self.telechargeur = Telechargeur(page)

        self.vue_liste = self._construire()
        self.racine = ft.Column(expand=True, controls=[self.vue_liste])
        self._construire_filtres()
        self._actualiser_seances()

    # ---------- fiche de présence d'une séance ----------------------------------------------
    def _ouvrir_fiche(self, id_seance: int) -> None:
        """Remplace l'emploi du temps par la fiche de présence de la séance cliquée."""
        from app_enseignant.views.fiche_presence_view import FichePresenceView

        self.fiche = FichePresenceView(self.page, id_seance, self.id_enseignant, on_retour=self._fermer_fiche)
        self.racine.controls = [self.fiche.racine]
        self.page.update()

    def _fermer_fiche(self) -> None:
        self.fiche = None
        self.racine.controls = [self.vue_liste]
        self.page.update()

    # ---------- construction ----------------------------------------------------------------
    def _construire(self) -> ft.Control:
        barre_haut = ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=Espaces.M,
            controls=[
                self.filtres,
                *boutons_export(lambda: self._exporter("xlsx"), lambda: self._exporter("pdf")),
            ],
        )
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=Espaces.L,
            controls=[
                barre_haut,
                self.bandeau,
                self.section_seances,
                ft.Container(height=Espaces.L),
            ],
        )

    def _construire_filtres(self) -> None:
        self.filtres.controls = [self._pastille_jour(jour) for jour in JOURS]

    def _pastille_jour(self, jour: str) -> ft.Control:
        actif = jour == self.jour_selectionne
        return ft.Container(
            key=f"filtre-{jour}",
            ink=True,
            on_click=lambda e, j=jour: self._changer_jour(j),
            padding=ft.Padding.symmetric(horizontal=18, vertical=9),
            border_radius=20,
            gradient=degrade_marque() if actif else None,
            bgcolor=None if actif else Couleurs.CARTE,
            border=None if actif else ft.Border.all(1, Couleurs.BORDURE),
            shadow=(
                ft.BoxShadow(
                    blur_radius=12,
                    color=teinte(Couleurs.PRIMAIRE, 0.35),
                    offset=ft.Offset(0, 4),
                )
                if actif
                else None
            ),
            content=ft.Text(
                jour,
                size=13,
                weight=ft.FontWeight.W_600 if actif else ft.FontWeight.W_500,
                color=Couleurs.BLANC if actif else Couleurs.TEXTE,
                no_wrap=True,
            ),
        )

    # ---------- filtre ----------------------------------------------------------------------
    def _changer_jour(self, jour: str) -> None:
        self.jour_selectionne = jour
        masquer_bandeau(self.bandeau)
        self._construire_filtres()
        self._actualiser_seances()
        self.page.update()

    def _seances_affichees(self):
        if self.jour_selectionne == "Tous":
            return self.seances
        return tuple(s for s in self.seances if s.jour == self.jour_selectionne)

    def _actualiser_seances(self) -> None:
        seances_filtrees = self._seances_affichees()

        titre, icone = "Mes séances", ft.Icons.CALENDAR_MONTH_OUTLINED

        if not seances_filtrees:
            self.zone_seances.controls = [
                etat_vide(
                    ft.Icons.EVENT_BUSY_OUTLINED,
                    "Aucune séance programmée",
                    "Aucune séance pour ce jour.",
                )
            ]
            detail = None
        else:
            if self.jour_selectionne == "Tous":
                self.zone_seances.controls = [self._grille(seances_filtrees)]
                titre, icone = "Emploi du temps de la semaine", ft.Icons.CALENDAR_VIEW_WEEK_OUTLINED
            else:
                self.zone_seances.controls = [
                    self._carte_seance(seance) for seance in seances_filtrees
                ]
            detail = f"{len(seances_filtrees)} séance(s)"

        self.section_seances.content = section(
            titre,
            icone,
            self.zone_seances,
            detail=detail,
            couleur=Couleurs.PRIMAIRE,
            cle="section-emploi-du-temps",
        )

    # ---------- export Excel / PDF ----------------------------------------------------------
    @staticmethod
    def _texte_seance(seance: Seance) -> str:
        return f"{seance.matiere}\n{seance.type_seance} • Salle {seance.salle}\n{seance.groupe}"

    def _preparer_export(self, seances):
        """(titre, nom de base du fichier, informations, en-têtes, lignes, options de mise en page)."""
        if self.jour_selectionne == "Tous":
            creneaux = sorted({(s.heure_debut, s.heure_fin) for s in seances})
            par_case: dict[tuple[str, tuple[str, str]], list[Seance]] = {}
            for s in seances:
                par_case.setdefault((s.jour, (s.heure_debut, s.heure_fin)), []).append(s)
            lignes = [
                (
                    f"{debut}\n{fin}",
                    *[
                        "\n\n".join(self._texte_seance(s) for s in par_case.get((jour, (debut, fin)), []))
                        for jour in JOURS_GRILLE
                    ],
                )
                for debut, fin in creneaux
            ]
            return (
                "Emploi du temps de la semaine",
                "semaine",
                ["Semaine complète"],
                ("Horaire", *JOURS_GRILLE),
                lignes,
                dict(
                    colonnes_centrees=(0,),
                    largeurs=(14, *([26] * len(JOURS_GRILLE))),
                    largeurs_relatives=(1.1, *([2.0] * len(JOURS_GRILLE))),
                    paysage=True,
                ),
            )

        triees = sorted(seances, key=lambda s: (s.heure_debut, s.heure_fin))
        lignes = [
            (f"{s.heure_debut} – {s.heure_fin}", s.matiere, s.type_seance, s.salle, s.groupe)
            for s in triees
        ]
        return (
            f"Emploi du temps — {self.jour_selectionne}",
            self.jour_selectionne,
            [f"Jour : {self.jour_selectionne}"],
            ENTETES_JOUR,
            lignes,
            dict(
                colonnes_centrees=(0, 2, 3),
                largeurs=(16, 32, 10, 12, 20),
                largeurs_relatives=(2.4, 5, 1.6, 2, 3.2),
                paysage=False,
            ),
        )

    def _exporter(self, format_fichier: str) -> None:
        """Exporte ce qui est affiché : la grille de la semaine, ou la liste du jour choisi."""
        seances = self._seances_affichees()
        if not seances:
            afficher_bandeau(self.bandeau, "Aucune séance à exporter.", succes=False)
            self.page.update()
            return

        titre, base, infos, entetes, lignes, options = self._preparer_export(seances)
        commun = dict(infos=infos, unite="séance(s)", total=len(seances), maintenant=datetime.now())
        try:
            if format_fichier == "xlsx":
                contenu = export.exporter_excel(
                    titre, entetes, lignes, nom_feuille="Emploi du temps",
                    colonnes_centrees=options["colonnes_centrees"], largeurs=options["largeurs"], **commun,
                )
            else:
                contenu = export.exporter_pdf(
                    titre, entetes, lignes, colonnes_centrees=options["colonnes_centrees"],
                    largeurs_relatives=options["largeurs_relatives"], paysage=options["paysage"], **commun,
                )
        except Exception as erreur:  # noqa: BLE001 - affichée à l'utilisateur
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
            self.page.update()
            return
        self.page.run_task(
            self._enregistrer_fichier, export.nom_fichier(base, format_fichier, "emploi_du_temps"), contenu
        )

    async def _enregistrer_fichier(self, nom: str, contenu: bytes) -> None:
        try:
            await self.telechargeur.enregistrer(nom, contenu, titre_dialogue="Enregistrer l'emploi du temps")
            afficher_bandeau(self.bandeau, f"Le fichier « {nom} » est prêt : vérifiez vos téléchargements.", succes=True)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
        self.page.update()

    # ---------- grille hebdomadaire (affichée avec le filtre « Tous ») ----------------------
    def _largeur_colonne_jour(self) -> int:
        """Largeur d'une colonne de jour, adaptée à la fenêtre (la grille défile horizontalement si besoin)."""
        largeur = self.page.width
        if not largeur:
            return LARGEUR_JOUR_DEFAUT
        if largeur < 768:                                  # mobile : pas de sidebar, marges réduites
            disponible = largeur - 2 * Espaces.M - 2 * (Espaces.L - 4)
        else:
            sidebar = LARGEUR_SIDEBAR_DEPLIEE if largeur >= 1100 else LARGEUR_SIDEBAR_REPLIEE
            disponible = largeur - sidebar - 2 * Espaces.L - 2 * (Espaces.L - 4)
        calcule = (disponible - LARGEUR_COLONNE_HORAIRE) / len(JOURS_GRILLE) - Espaces.S
        return int(max(LARGEUR_JOUR_MIN, min(LARGEUR_JOUR_MAX, calcule)))

    def _grille(self, seances) -> ft.Control:
        creneaux = sorted({(s.heure_debut, s.heure_fin) for s in seances})
        par_case: dict[tuple[str, tuple[str, str]], list[Seance]] = {}
        for s in seances:
            par_case.setdefault((s.jour, (s.heure_debut, s.heure_fin)), []).append(s)

        largeur = self._largeur_colonne_jour()
        entete = ft.Row(
            spacing=Espaces.S,
            controls=[
                self._cellule_entete("Horaire", LARGEUR_COLONNE_HORAIRE),
                *[self._cellule_entete(jour, largeur) for jour in JOURS_GRILLE],
            ],
        )
        lignes = [
            ft.Row(
                spacing=Espaces.S,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    self._cellule_horaire(debut, fin),
                    *[
                        self._cellule_jour(jour, debut, largeur, par_case.get((jour, (debut, fin)), []))
                        for jour in JOURS_GRILLE
                    ],
                ],
            )
            for debut, fin in creneaux
        ]
        return ft.Row(
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Column(
                    key="grille-emploi-du-temps",
                    spacing=Espaces.S,
                    controls=[entete, *lignes],
                )
            ],
        )

    def _cellule_entete(self, texte: str, largeur: int) -> ft.Control:
        return ft.Container(
            width=largeur,
            height=40,
            alignment=ft.Alignment.CENTER,
            border_radius=Rayons.PETIT + 2,
            bgcolor=Couleurs.PRIMAIRE_PALE,
            content=ft.Text(
                texte,
                size=13,
                weight=ft.FontWeight.BOLD,
                color=Couleurs.PRIMAIRE,
                no_wrap=True,
            ),
        )

    def _cellule_horaire(self, debut: str, fin: str) -> ft.Control:
        return ft.Container(
            width=LARGEUR_COLONNE_HORAIRE,
            height=HAUTEUR_CELLULE,
            alignment=ft.Alignment.CENTER,
            border_radius=Rayons.MOYEN,
            bgcolor=Couleurs.FOND,
            border=ft.Border.all(1, Couleurs.BORDURE),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=2,
                controls=[
                    ft.Icon(ft.Icons.ACCESS_TIME, size=16, color=Couleurs.PRIMAIRE),
                    ft.Text(debut, size=14, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                    ft.Text(fin, size=11.5, color=Couleurs.TEXTE_DOUX),
                ],
            ),
        )

    def _cellule_jour(self, jour: str, debut: str, largeur: int, seances: list[Seance]) -> ft.Control:
        if not seances:
            return ft.Container(
                key=f"cellule-{jour}-{debut}",
                width=largeur,
                height=HAUTEUR_CELLULE,
                border_radius=Rayons.MOYEN,
                bgcolor=Couleurs.CARTE,
                border=ft.Border.all(1, Couleurs.BORDURE),
            )
        return ft.Column(
            key=f"cellule-{jour}-{debut}",
            spacing=Espaces.S,
            controls=[self._bloc_seance(s, largeur) for s in seances],
        )

    def _bloc_seance(self, seance: Seance, largeur: int) -> ft.Control:
        couleur = COULEURS_TYPES.get(seance.type_seance.upper(), Couleurs.INFO)

        def detail(icone, texte):
            return ft.Row(
                spacing=4,
                controls=[
                    ft.Icon(icone, size=13, color=Couleurs.TEXTE_DOUX),
                    ft.Text(
                        texte,
                        size=11,
                        color=Couleurs.TEXTE_DOUX,
                        no_wrap=True,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        expand=True,
                        tooltip=texte,
                    ),
                ],
            )

        return ft.Container(
            key=f"seance-{seance.id}",
            ink=True,
            tooltip="Voir la fiche de présence",
            on_click=lambda e, s=seance: self._ouvrir_fiche(s.id),
            width=largeur,
            height=HAUTEUR_CELLULE,
            padding=10,
            border_radius=Rayons.MOYEN,
            bgcolor=teinte(couleur, 0.12),
            border=ft.Border.all(1, teinte(couleur, 0.35)),
            content=ft.Column(
                spacing=3,
                controls=[
                    ft.Text(seance.type_seance, size=10.5, weight=ft.FontWeight.BOLD, color=couleur),
                    ft.Text(
                        seance.matiere,
                        size=12.5,
                        weight=ft.FontWeight.BOLD,
                        color=Couleurs.TEXTE,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        tooltip=seance.matiere,
                    ),
                    detail(ft.Icons.PLACE_OUTLINED, f"Salle {seance.salle}"),
                    detail(ft.Icons.GROUPS_OUTLINED, seance.groupe),
                ],
            ),
        )

    # ---------- carte d'une séance (affichée quand un jour est sélectionné) -----------------
    def _carte_seance(self, seance: Seance) -> ft.Control:
        couleur = COULEURS_TYPES.get(
            seance.type_seance.upper(),
            Couleurs.INFO,
        )

        def detail(icone, texte):
            return ft.Row(
                spacing=5,
                tight=True,
                controls=[
                    ft.Icon(icone, size=14, color=Couleurs.TEXTE_DOUX),
                    ft.Text(texte, size=12, color=Couleurs.TEXTE_DOUX),
                ],
            )

        return ft.Container(
            key=f"seance-{seance.id}",
            ink=True,
            tooltip="Voir la fiche de présence",
            on_click=lambda e, s=seance: self._ouvrir_fiche(s.id),
            padding=Espaces.M - 2,
            bgcolor=Couleurs.CARTE,
            border=ft.Border.all(1, Couleurs.BORDURE),
            border_radius=Rayons.MOYEN,
            content=ft.Row(
                spacing=Espaces.M,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        width=78,
                        padding=Espaces.S,
                        border_radius=Rayons.MOYEN,
                        bgcolor=teinte(couleur),
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=2,
                            controls=[
                                ft.Icon(ft.Icons.ACCESS_TIME, color=couleur, size=18),
                                ft.Text(
                                    seance.heure_debut,
                                    weight=ft.FontWeight.BOLD,
                                    color=Couleurs.TEXTE,
                                    size=14,
                                ),
                                ft.Text(
                                    seance.heure_fin,
                                    size=11.5,
                                    color=Couleurs.TEXTE_DOUX,
                                ),
                            ],
                        ),
                    ),
                    ft.Column(
                        expand=True,
                        spacing=6,
                        controls=[
                            ft.Text(
                                seance.matiere,
                                size=14.5,
                                weight=ft.FontWeight.BOLD,
                                color=Couleurs.TEXTE,
                            ),
                            ft.Row(
                                wrap=True,
                                spacing=Espaces.M,
                                run_spacing=4,
                                controls=[
                                    detail(ft.Icons.CALENDAR_TODAY_OUTLINED, seance.jour),
                                    detail(ft.Icons.PLACE_OUTLINED, f"Salle {seance.salle}"),
                                    detail(ft.Icons.GROUPS_OUTLINED, seance.groupe),
                                ],
                            ),
                        ],
                    ),
                    pastille(seance.type_seance, couleur),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=Couleurs.TEXTE_DOUX),
                ],
            ),
        )


def creer_emploi_du_temps(
    page: ft.Page,
    id_enseignant: int,
) -> ft.Control:
    return EmploiDuTempsView(page, id_enseignant).racine
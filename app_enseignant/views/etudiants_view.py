"""Vue « Mes étudiants » de l'enseignant.

Deux affichages dans le même écran :
- une liste de cartes, une par liste (groupe) de l'enseignant, avec niveau et spécialité ;
- au clic sur une carte : les étudiants de cette liste (recherche) et l'export Excel / PDF.

Le titre et le sous-titre sont affichés par la barre supérieure de la coque commune.
La logique métier est inchangée : les étudiants sont chargés par EtudiantsController.
"""

from __future__ import annotations

from datetime import datetime

import flet as ft

from app_enseignant.controllers.etudiants_controller import EtudiantsController
from app_enseignant.models.etudiants import Etudiant
from commun.utils.composants import (
    afficher_bandeau,
    bandeau_message,
    etat_vide,
    icone_teintee,
    masquer_bandeau,
    pastille,
    section,
)
from commun.utils import export
from commun.utils.boutons_export import boutons_export
from commun.utils.enregistrement import Telechargeur
from commun.utils.theme import Couleurs, Espaces, Rayons

ENTETES_EXPORT = ("Matricule", "Nom", "Prénom")


class EtudiantsView:

    def __init__(self, page: ft.Page, id_enseignant: int):
        self.page = page
        self.controller = EtudiantsController(id_enseignant)

        self.etudiants = self.controller.charger_etudiants()
        self.groupes = self._regrouper(self.etudiants)
        self.groupe_ouvert: str | None = None

        self.bandeau = bandeau_message()
        self.recherche = ft.TextField(
            key="recherche-etudiants",
            hint_text="Rechercher par matricule, nom ou prénom...",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._actualiser_tableau,
            expand=True,
            filled=True,
            bgcolor=Couleurs.CARTE,
            color=Couleurs.TEXTE,
            text_size=14,
            cursor_color=Couleurs.PRIMAIRE,
            border=ft.OutlineInputBorder(
                border_radius=Rayons.MOYEN,
                side=ft.BorderSide(1, Couleurs.BORDURE),
            ),
            focused_border_color=Couleurs.PRIMAIRE,
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        )
        self.zone_tableau = ft.Container()
        self.compteur = ft.Text(color=Couleurs.TEXTE_DOUX, size=13)
        self.telechargeur = Telechargeur(page)

        self.contenu = ft.Column(spacing=Espaces.L)
        self.racine = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[self.contenu, ft.Container(height=Espaces.L)],
        )
        self._afficher_listes()

    # ---------- données ---------------------------------------------------------------------
    @staticmethod
    def _regrouper(etudiants) -> dict[str, list[Etudiant]]:
        """Étudiants par liste, listes triées par niveau puis par nom."""
        par_groupe: dict[str, list[Etudiant]] = {}
        for etudiant in etudiants:
            par_groupe.setdefault(etudiant.groupe, []).append(etudiant)
        cles = sorted(
            par_groupe,
            key=lambda g: (sorted({e.niveau for e in par_groupe[g]}), g.lower()),
        )
        return {cle: par_groupe[cle] for cle in cles}

    # ---------- affichage 1 : les listes ----------------------------------------------------
    def _afficher_listes(self) -> None:
        self.groupe_ouvert = None
        masquer_bandeau(self.bandeau)

        if not self.groupes:
            corps: ft.Control = etat_vide(
                ft.Icons.GROUP_OFF_OUTLINED,
                "Aucune liste d'étudiants",
                "Les listes apparaissent dès qu'une séance vous est attribuée.",
            )
        else:
            corps = ft.ResponsiveRow(
                spacing=Espaces.M,
                run_spacing=Espaces.M,
                controls=[self._carte_liste(g, es) for g, es in self.groupes.items()],
            )

        self.contenu.controls = [
            section(
                "Mes listes",
                ft.Icons.GROUP_OUTLINED,
                corps,
                detail=f"{len(self.groupes)} liste(s)" if self.groupes else None,
                couleur=Couleurs.PRIMAIRE,
                cle="section-listes",
            )
        ]

    def _carte_liste(self, groupe: str, etudiants: list[Etudiant]) -> ft.Control:
        niveaux = " / ".join(sorted({e.niveau for e in etudiants}))
        specialites = " / ".join(sorted({e.specialite for e in etudiants}))
        return ft.Container(
            key=f"liste-{groupe}",
            col={"xs": 12, "sm": 6, "xl": 4},
            ink=True,
            on_click=lambda e, g=groupe: self._ouvrir_liste(g),
            padding=Espaces.M,
            bgcolor=Couleurs.CARTE,
            border=ft.Border.all(1, Couleurs.BORDURE),
            border_radius=Rayons.MOYEN,
            content=ft.Row(
                spacing=Espaces.M,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    icone_teintee(ft.Icons.GROUPS_OUTLINED, Couleurs.PRIMAIRE, 48),
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text(
                                groupe,
                                size=14.5,
                                weight=ft.FontWeight.BOLD,
                                color=Couleurs.TEXTE,
                                no_wrap=True,
                                overflow=ft.TextOverflow.ELLIPSIS,
                                tooltip=groupe,
                            ),
                            ft.Text(
                                f"Niveau : {niveaux}",
                                size=12,
                                color=Couleurs.TEXTE_DOUX,
                                no_wrap=True,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(
                                f"Spécialité : {specialites}",
                                size=12,
                                color=Couleurs.TEXTE_DOUX,
                                no_wrap=True,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Row(
                                tight=True,
                                controls=[pastille(f"{len(etudiants)} étudiant(s)", Couleurs.PRIMAIRE)],
                            ),
                        ],
                    ),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=Couleurs.TEXTE_DOUX),
                ],
            ),
        )

    # ---------- affichage 2 : les étudiants d'une liste -------------------------------------
    def _ouvrir_liste(self, groupe: str) -> None:
        self.groupe_ouvert = groupe
        self.recherche.value = ""
        masquer_bandeau(self.bandeau)
        etudiants = self.groupes[groupe]

        retour = ft.Container(
            key="retour-listes",
            ink=True,
            on_click=lambda e: self._retour(),
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            border_radius=20,
            bgcolor=Couleurs.CARTE,
            border=ft.Border.all(1, Couleurs.BORDURE),
            content=ft.Row(
                tight=True,
                spacing=6,
                controls=[
                    ft.Icon(ft.Icons.ARROW_BACK, size=16, color=Couleurs.PRIMAIRE),
                    ft.Text("Mes listes", size=13, weight=ft.FontWeight.W_600, color=Couleurs.PRIMAIRE),
                ],
            ),
        )

        titre = ft.Row(
            key="titre-liste",
            spacing=Espaces.M,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                retour,
                ft.Container(width=1, height=34, bgcolor=Couleurs.BORDURE),
                ft.Column(
                    expand=True,
                    spacing=2,
                    controls=[
                        ft.Text(
                            groupe,
                            size=19,
                            weight=ft.FontWeight.BOLD,
                            color=Couleurs.TEXTE,
                            no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            tooltip=groupe,
                        ),
                        ft.Text(
                            self._informations(etudiants),
                            size=12.5,
                            color=Couleurs.TEXTE_DOUX,
                            no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            ],
        )

        barre_outils = ft.Row(
            spacing=Espaces.S,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self.recherche,
                *boutons_export(lambda: self._exporter("xlsx"), lambda: self._exporter("pdf")),
            ],
        )

        self.contenu.controls = [
            titre,
            self.bandeau,
            barre_outils,
            self.compteur,
            section(
                "Liste des étudiants",
                ft.Icons.GROUP_OUTLINED,
                self.zone_tableau,
                detail=f"{len(etudiants)} étudiant(s)",
                couleur=Couleurs.PRIMAIRE,
                cle="section-etudiants",
            ),
        ]
        self._actualiser_tableau()

    def _retour(self) -> None:
        self._afficher_listes()
        self.page.update()

    def _etudiants_filtres(self) -> list[Etudiant]:
        terme = (self.recherche.value or "").strip().lower()
        return [
            e for e in self.groupes.get(self.groupe_ouvert or "", [])
            if terme in e.matricule.lower() or terme in e.nom.lower() or terme in e.prenom.lower()
        ]

    def _actualiser_tableau(self, e=None) -> None:
        total = len(self.groupes.get(self.groupe_ouvert or "", []))
        filtres = self._etudiants_filtres()
        self.compteur.value = f"{len(filtres)} étudiant(s) trouvé(s) sur {total}"

        if not filtres:
            self.zone_tableau.content = etat_vide(
                ft.Icons.PERSON_SEARCH_OUTLINED,
                "Aucun étudiant trouvé.",
                "Modifiez votre recherche.",
            )
        else:
            lignes = [self._ligne_tableau((export.TITRE_NUMERO, *ENTETES_EXPORT), entete=True)]
            lignes += [
                self._ligne_tableau((str(n), et.matricule, et.nom, et.prenom), pair=n % 2 == 0)
                for n, et in enumerate(filtres, start=1)
            ]
            self.zone_tableau.content = ft.Column(key="tableau-etudiants", spacing=2, controls=lignes)

    def _ligne_tableau(self, valeurs, *, entete: bool = False, pair: bool = False) -> ft.Control:
        """Une ligne du tableau : les colonnes se partagent la largeur disponible."""
        proportions = (None, 3, 4, 4)  # N° : largeur fixe ; les autres colonnes s'étirent
        cellules = []
        for i, (valeur, part) in enumerate(zip(valeurs, proportions)):
            texte = ft.Text(
                valeur,
                size=12.5 if entete else 13.5,
                weight=ft.FontWeight.BOLD if entete or i == 2 else ft.FontWeight.W_500,
                color=Couleurs.PRIMAIRE if entete else Couleurs.TEXTE,
                no_wrap=True,
                overflow=ft.TextOverflow.ELLIPSIS,
                tooltip=None if entete else valeur,
                text_align=ft.TextAlign.CENTER if i == 0 else ft.TextAlign.START,
            )
            if part is None:
                cellules.append(ft.Container(width=48, content=texte))
            else:
                cellules.append(ft.Container(expand=part, content=texte))
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=Espaces.M, vertical=12),
            border_radius=Rayons.PETIT + 2,
            bgcolor=Couleurs.PRIMAIRE_PALE if entete else (Couleurs.FOND if pair else Couleurs.CARTE),
            content=ft.Row(spacing=Espaces.M, controls=cellules),
        )

    # ---------- export ----------------------------------------------------------------------
    @staticmethod
    def _informations(etudiants: list[Etudiant]) -> str:
        niveaux = " / ".join(sorted({e.niveau for e in etudiants}))
        specialites = " / ".join(sorted({e.specialite for e in etudiants}))
        return f"Niveau : {niveaux}  •  Spécialité : {specialites}"

    def _exporter(self, format_fichier: str) -> None:
        """Exporte TOUS les étudiants de la liste ouverte (indépendamment de la recherche)."""
        groupe = self.groupe_ouvert
        if groupe is None:
            return
        etudiants = self.groupes[groupe]
        parametres = dict(
            infos=[self._informations(etudiants)],
            unite="étudiant(s)",
            numeroter=True,
            maintenant=datetime.now(),
        )
        lignes = [(e.matricule, e.nom, e.prenom) for e in etudiants]
        titre = f"Liste des étudiants — {groupe}"
        try:
            if format_fichier == "xlsx":
                contenu = export.exporter_excel(
                    titre, ENTETES_EXPORT, lignes, nom_feuille="Étudiants",
                    largeurs=(18, 26, 26), colonnes_centrees=(0,), **parametres,
                )
            else:
                contenu = export.exporter_pdf(
                    titre, ENTETES_EXPORT, lignes, largeurs_relatives=(3.6, 6.0, 6.1),
                    colonnes_centrees=(0,), pied_de_page=export.NOM_SYSTEME, **parametres,
                )
        except Exception as erreur:  # noqa: BLE001 - affichée à l'utilisateur
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
            self.page.update()
            return
        self.page.run_task(
            self._enregistrer_fichier, export.nom_fichier(groupe, format_fichier, "etudiants"), contenu
        )

    async def _enregistrer_fichier(self, nom: str, contenu: bytes) -> None:
        try:
            await self.telechargeur.enregistrer(
                nom, contenu, titre_dialogue="Enregistrer la liste des étudiants"
            )
            afficher_bandeau(self.bandeau, f"Le fichier « {nom} » est prêt : vérifiez vos téléchargements.", succes=True)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
        self.page.update()


def creer_etudiants(
    page: ft.Page,
    id_enseignant: int,
) -> ft.Control:
    return EtudiantsView(page, id_enseignant).racine
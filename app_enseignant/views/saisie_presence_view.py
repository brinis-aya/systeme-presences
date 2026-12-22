"""« Listes de présence » : une carte par liste de présence, un clic ouvre directement la fiche.

- Une carte = une liste d'étudiants + une matière + un type : « M1 ISI G1 • Génie logiciel • COUR »
  et « M1 ISI G1 • Génie logiciel • TD » sont deux cartes séparées.
- Si ce cours a plusieurs créneaux dans la semaine, ils partagent la même fiche (même chose depuis
  l'emploi du temps).
- Les présences viennent des badges : on consulte et on corrige.

Le titre et le sous-titre sont affichés par la barre supérieure de la coque commune.
"""

from __future__ import annotations

import flet as ft

from app_enseignant.controllers.emploi_du_temps_controller import EmploiDuTempsController
from app_enseignant.models.emploi_du_temps import Seance
from app_enseignant.views.fiche_presence_view import FichePresenceView
from commun.utils.composants import etat_vide, icone_teintee, pastille, section
from commun.utils.theme import Couleurs, Espaces, Rayons

ORDRE_TYPES = {"COUR": 0, "TD": 1, "TP": 2}
COULEURS_TYPES = {"COUR": Couleurs.PRIMAIRE, "TD": Couleurs.AVERTISSEMENT, "TP": Couleurs.SUCCES}
ORDRE_JOURS = {"Dimanche": 1, "Lundi": 2, "Mardi": 3, "Mercredi": 4, "Jeudi": 5, "Vendredi": 6, "Samedi": 7}

Cle = tuple[str, str, str]      # (liste, matière, type)


def _ordre_seance(s: Seance) -> tuple:
    return (ORDRE_JOURS.get(s.jour, 9), s.heure_debut, s.id)


def _ordre_liste(cle: Cle) -> tuple:
    liste, matiere, type_seance = cle
    return (liste.lower(), matiere.lower(), ORDRE_TYPES.get(type_seance.upper(), 9), type_seance)


def cle_carte(cle: Cle) -> str:
    return "liste-" + "-".join(cle)


class SaisiePresenceView:

    def __init__(self, page: ft.Page, id_enseignant: int):
        self.page = page
        self.id_enseignant = id_enseignant
        self.controller = EmploiDuTempsController(id_enseignant)

        self.listes = self._regrouper(self.controller.charger_seances())     # {(liste, matière, type): séances}
        self.liste_ouverte: Cle | None = None
        self.fiche: FichePresenceView | None = None

        self.contenu = ft.Column(expand=True, spacing=Espaces.L)
        self.racine = ft.Column(
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[self.contenu],
        )
        self._afficher_listes()

    # ---------- données ---------------------------------------------------------------------
    @staticmethod
    def _regrouper(seances) -> dict[Cle, list[Seance]]:
        par_cle: dict[Cle, list[Seance]] = {}
        for s in seances:
            par_cle.setdefault((s.groupe, s.matiere, s.type_seance), []).append(s)
        return {c: sorted(par_cle[c], key=_ordre_seance) for c in sorted(par_cle, key=_ordre_liste)}

    # ---------- les cartes ------------------------------------------------------------------
    def _afficher_listes(self) -> None:
        self.liste_ouverte = None
        self.fiche = None

        if not self.listes:
            corps: ft.Control = etat_vide(
                ft.Icons.GROUP_OFF_OUTLINED,
                "Aucune liste",
                "Les listes apparaissent dès qu'une séance vous est attribuée.",
            )
        else:
            corps = ft.ResponsiveRow(
                spacing=Espaces.M,
                run_spacing=Espaces.M,
                controls=[self._carte(c, s) for c, s in self.listes.items()],
            )
        self.contenu.scroll = ft.ScrollMode.AUTO
        self.contenu.controls = [
            section(
                "Mes listes",
                ft.Icons.FACT_CHECK_OUTLINED,
                corps,
                detail=f"{len(self.listes)} liste(s)" if self.listes else None,
                couleur=Couleurs.PRIMAIRE,
                cle="section-listes",
            ),
            ft.Container(height=Espaces.L),
        ]

    def _carte(self, cle: Cle, seances: list[Seance]) -> ft.Control:
        liste, matiere, type_seance = cle
        couleur = COULEURS_TYPES.get(type_seance.upper(), Couleurs.INFO)
        creneaux = f"{len(seances)} créneau(x) par semaine"
        return ft.Container(
            key=cle_carte(cle),
            col={"xs": 12, "sm": 6, "xl": 4},
            ink=True,
            on_click=lambda e, c=cle: self._ouvrir(c),
            padding=Espaces.M,
            bgcolor=Couleurs.CARTE,
            border=ft.Border.all(1, Couleurs.BORDURE),
            border_radius=Rayons.MOYEN,
            content=ft.Row(
                spacing=Espaces.M,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    icone_teintee(ft.Icons.GROUPS_OUTLINED, couleur, 48),
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text(liste, size=15, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE,
                                    no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, tooltip=liste),
                            ft.Text(matiere, size=13, color=Couleurs.TEXTE, no_wrap=True,
                                    overflow=ft.TextOverflow.ELLIPSIS, tooltip=matiere),
                            ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                                pastille(type_seance, couleur),
                                ft.Text(creneaux, size=11.5, color=Couleurs.TEXTE_DOUX, no_wrap=True,
                                        overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                            ]),
                        ],
                    ),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT, color=Couleurs.TEXTE_DOUX),
                ],
            ),
        )

    # ---------- la fiche --------------------------------------------------------------------
    def _ouvrir(self, cle: Cle) -> None:
        """Ouvre la fiche de cette liste de présence ; tous ses créneaux partagent cette même fiche."""
        self.liste_ouverte = cle
        self.fiche = FichePresenceView(self.page, self.listes[cle][0].id, self.id_enseignant,
                                       on_retour=self._retour)
        self.contenu.scroll = None            # c'est la fiche qui défile
        self.contenu.controls = [self.fiche.racine]
        self.page.update()

    def _retour(self) -> None:
        self._afficher_listes()
        self.page.update()


def creer_saisie_presence(page: ft.Page, id_enseignant: int) -> ft.Control:
    return SaisiePresenceView(page, id_enseignant).racine
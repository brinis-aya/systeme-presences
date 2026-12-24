"""Fiche de présence d'une séance : étudiants en lignes, dates en colonnes, pastilles P / R / A.

- Les noms restent à gauche et les totaux à droite pendant que les dates défilent.
- Un clic sur une pastille ouvre la fenêtre de correction (Présent / Retard + minutes / Absent,
  motif facultatif) ; chaque vraie modification est journalisée par le service.
- Export Excel / PDF de toute la fiche (indépendamment de la recherche).
- « Séance d'aujourd'hui » : saisie manuelle de secours quand personne n'a badgé.

Le titre de l'écran est affiché par la barre supérieure de la coque commune.
La logique est dans FichePresenceController : cette vue ne fait qu'afficher et appeler.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable

import flet as ft

from app_enseignant.controllers.fiche_presence_controller import FichePresenceController
from app_enseignant.models.fiche_presence import (
    ABSENT, NON_EVALUE, PRESENT, RETARD, CellulePresence, FichePresence, LigneEtudiant,
)
from app_enseignant.services import export_fiche_presence_service as export_fiche
from commun.utils.boutons_export import boutons_export
from commun.utils.composants import (
    afficher_bandeau, bandeau_message, confirmer, etat_vide, section, teinte,
)
from commun.utils.enregistrement import Telechargeur
from commun.utils.theme import Couleurs, Espaces, Rayons

HAUTEUR_LIGNE = 62
LARGEUR_DATE = 84
LARGEUR_NUMERO = 40
LARGEUR_NOM = 230
LARGEUR_NOM_MOBILE = 160
LARGEUR_TOTAL = 44
LARGEUR_TAUX = 64
SEUIL_MOBILE = 768

COULEURS = {PRESENT: Couleurs.SUCCES, RETARD: Couleurs.AVERTISSEMENT, ABSENT: Couleurs.DANGER,
            NON_EVALUE: Couleurs.TEXTE_DOUX}
LETTRES = {PRESENT: "P", RETARD: "R", ABSENT: "A", NON_EVALUE: "—"}
LIBELLES = {PRESENT: "Présent", RETARD: "Retard", ABSENT: "Absent", NON_EVALUE: "Non évalué"}

COULEURS["sortie_non_badgee"] = Couleurs.AVERTISSEMENT
LETTRES["sortie_non_badgee"] = "S"
LIBELLES["sortie_non_badgee"] = "Sortie non badgée"


def libelle_statut(statut: str | None, minutes: int | None = None) -> str:
    if statut is None:
        return "—"
    if statut == RETARD and minutes:
        return f"Retard ({minutes} min)"
    return LIBELLES.get(statut, statut)


class FichePresenceView:

    def __init__(self, page: ft.Page, id_seance: int, id_enseignant: int,
                 on_retour: Callable[[], None] | None = None, controller=None):
        self.page = page
        self.id_seance = id_seance
        self.on_retour = on_retour
        self.controller = controller or FichePresenceController(id_enseignant)
        self.telechargeur = Telechargeur(page)

        self.fiche: FichePresence | None = None
        self.erreur_chargement: str | None = None

        self.bandeau = bandeau_message()
        self.zone_tableau = ft.Container()
        self.recherche = ft.TextField(
            key="recherche-fiche",
            hint_text="Rechercher par matricule, nom ou prénom...",
            prefix_icon=ft.Icons.SEARCH,
            on_change=self._actualiser_tableau,
            expand=True,
            filled=True,
            bgcolor=Couleurs.CARTE,
            color=Couleurs.TEXTE,
            text_size=14,
            cursor_color=Couleurs.PRIMAIRE,
            border=ft.OutlineInputBorder(border_radius=Rayons.MOYEN, side=ft.BorderSide(1, Couleurs.BORDURE)),
            focused_border_color=Couleurs.PRIMAIRE,
            content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
        )

        # état de la fenêtre de correction
        self._edition: dict | None = None
        self.choix_statut = ft.Row(spacing=Espaces.S, wrap=True)
        self.champ_minutes = ft.TextField(
            key="champ-minutes", label="Minutes de retard", hint_text="1 à 600", width=190,
            keyboard_type=ft.KeyboardType.NUMBER, text_size=14, cursor_color=Couleurs.PRIMAIRE,
            border_color=Couleurs.BORDURE, focused_border_color=Couleurs.PRIMAIRE,
            border_radius=Rayons.MOYEN,
        )
        self.champ_motif = ft.TextField(
            key="champ-motif", label="Motif obligatoire", text_size=14, max_length=200,
            cursor_color=Couleurs.PRIMAIRE, border_color=Couleurs.BORDURE,
            focused_border_color=Couleurs.PRIMAIRE, border_radius=Rayons.MOYEN,
        )
        self.texte_erreur = ft.Text(key="erreur-modification", color=Couleurs.DANGER, size=12.5, visible=False)

        self.contenu = ft.Column(spacing=Espaces.L)
        self.racine = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[self.contenu, ft.Container(height=Espaces.L)],
        )
        self._charger()
        self._afficher()

    # ---------- données ---------------------------------------------------------------------
    def _charger(self) -> None:
        try:
            self.fiche = self.controller.charger_fiche(self.id_seance)
            self.erreur_chargement = None
        except ValueError as erreur:
            self.fiche = None
            self.erreur_chargement = str(erreur)

    def _recharger(self) -> None:
        self._charger()
        self._afficher()

    def _lignes_filtrees(self) -> tuple[LigneEtudiant, ...]:
        if self.fiche is None:
            return ()
        terme = (self.recherche.value or "").strip().lower()
        return tuple(
            l for l in self.fiche.lignes
            if terme in l.matricule.lower() or terme in l.nom.lower() or terme in l.prenom.lower()
        )

    # ---------- affichage -------------------------------------------------------------------
    def _afficher(self) -> None:
        if self.fiche is None:
            self.contenu.controls = [
                self._entete_fiche(None),
                etat_vide(ft.Icons.EVENT_BUSY_OUTLINED, "Fiche indisponible",
                          self.erreur_chargement or "Séance introuvable."),
            ]
            return

        # Pas de clé sur l'en-tête ni sur la section : ils sont reconstruits autour de contrôles réutilisés (recherche,
        # zone_tableau), et Flet ne suivrait plus ces contrôles après un rechargement.
        self.contenu.controls = [
            self._entete_fiche(self.fiche),
            self.bandeau,
            section(
                "Présences par date",
                ft.Icons.FACT_CHECK_OUTLINED,
                self.zone_tableau,
                detail=f"{len(self.fiche.colonnes)} date(s)",
                couleur=Couleurs.PRIMAIRE,
            ),
        ]
        self._actualiser_tableau()

    def _largeur_contenu(self) -> float | None:
        largeur = self.page.width
        if not largeur:
            return None
        sidebar = 0 if largeur < SEUIL_MOBILE else (268 if largeur >= 1100 else 76)
        return largeur - sidebar

    def _entete_fiche(self, fiche: FichePresence | None) -> ft.Control:
        """Retour + titre, puis (sur écran large, sur la même ligne) recherche, historique, Excel, PDF et « + »."""
        large = (self._largeur_contenu() or 1200) >= 900
        titre: list[ft.Control] = self._elements_titre(fiche, expand=2 if large else True)
        if fiche is None:
            return ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                          controls=titre)

        self.recherche.expand = 3 if large else True
        outils = [
            self.recherche,
            self._bouton_icone("historique", ft.Icons.HISTORY, "Historique des modifications",
                               lambda e: self._ouvrir_historique()),
            *boutons_export(lambda: self._exporter("xlsx"), lambda: self._exporter("pdf")),
            self._bouton_icone("ajouter-seance-du-jour", ft.Icons.ADD, "Ajouter la séance d'aujourd'hui",
                               lambda e: self._demander_seance_du_jour()),
        ]
        if large:
            return ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                          controls=[*titre, *outils])
        return ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=titre),
            ft.Row(spacing=Espaces.S, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=outils),
        ])

    def _elements_titre(self, fiche: FichePresence | None, expand) -> list[ft.Control]:
        elements: list[ft.Control] = []
        if self.on_retour is not None:
            elements += [
                ft.Container(
                    key="retour-fiche",
                    ink=True,
                    on_click=lambda e: self.on_retour(),
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    border_radius=20,
                    bgcolor=Couleurs.CARTE,
                    border=ft.Border.all(1, Couleurs.BORDURE),
                    content=ft.Row(tight=True, spacing=6, controls=[
                        ft.Icon(ft.Icons.ARROW_BACK, size=16, color=Couleurs.PRIMAIRE),
                        ft.Text("Retour", size=13, weight=ft.FontWeight.W_600, color=Couleurs.PRIMAIRE),
                    ]),
                ),
                ft.Container(width=1, height=34, bgcolor=Couleurs.BORDURE),
            ]
        if fiche is not None:
            s = fiche.seance
            titre = f"{s.matiere} • {s.type_seance}"
            detail = (f"{len(s.creneaux)} créneaux par semaine" if len(s.creneaux) > 1
                      else export_fiche.resume_creneaux(fiche))
            infos = f"{s.groupe}  •  {detail}"
            aide = f"{s.groupe}  •  " + export_fiche.resume_creneaux(fiche)
            elements.append(ft.Column(expand=expand, spacing=2, controls=[
                ft.Text(titre, size=19, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE,
                        no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, tooltip=titre),
                ft.Text(infos, size=12.5, color=Couleurs.TEXTE_DOUX,
                        no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, tooltip=aide),
            ]))
        return elements

    @staticmethod
    def _bouton_icone(cle: str, icone, infobulle: str, action) -> ft.Control:
        return ft.IconButton(
            key=cle,
            icon=icone,
            icon_color=Couleurs.PRIMAIRE,
            icon_size=20,
            tooltip=infobulle,
            on_click=action,
            style=ft.ButtonStyle(
                bgcolor=Couleurs.CARTE,
                side=ft.BorderSide(1, Couleurs.BORDURE),
                shape=ft.RoundedRectangleBorder(radius=Rayons.MOYEN),
            ),
        )

    # ---------- tableau ---------------------------------------------------------------------
    def _largeur_nom(self) -> int:
        largeur = self.page.width
        return LARGEUR_NOM_MOBILE if largeur and largeur < SEUIL_MOBILE else LARGEUR_NOM

    def _dates_tiennent(self, nb_dates: int, largeur_nom: int) -> bool:
        """Vrai si toutes les colonnes de dates tiennent dans la largeur disponible de la fenêtre."""
        largeur = self.page.width
        if not largeur:
            return nb_dates <= 6
        sidebar = 0 if largeur < SEUIL_MOBILE else (268 if largeur >= 1100 else 76)
        marges = 2 * Espaces.L + 2 * (Espaces.L - 4) + 3 * Espaces.S
        fixes = LARGEUR_NUMERO + largeur_nom + 3 * LARGEUR_TOTAL + LARGEUR_TAUX + 12
        return nb_dates * (LARGEUR_DATE + 2) <= largeur - sidebar - marges - fixes

    def _actualiser_tableau(self, e=None) -> None:
        if self.fiche is None:
            return
        total = len(self.fiche.lignes)
        lignes = self._lignes_filtrees()

        if total == 0:
            self.zone_tableau.content = etat_vide(
                ft.Icons.GROUP_OFF_OUTLINED, "Aucun étudiant dans ce groupe.")
        elif not self.fiche.colonnes:
            self.zone_tableau.content = etat_vide(
                ft.Icons.EVENT_BUSY_OUTLINED,
                "Aucune séance n'a encore eu lieu.",
                "Les dates apparaissent dès que des présences sont enregistrées. "
                "Vous pouvez aussi ajouter la séance d'aujourd'hui.")
        elif not lignes:
            self.zone_tableau.content = etat_vide(
                ft.Icons.PERSON_SEARCH_OUTLINED, "Aucun étudiant trouvé.", "Modifiez votre recherche.")
        else:
            self.zone_tableau.content = self._tableau(lignes)

    def _tableau(self, lignes: tuple[LigneEtudiant, ...]) -> ft.Control:
        fiche = self.fiche
        largeur_nom = self._largeur_nom()

        gauche = ft.Column(spacing=2, controls=[
            self._entete_gauche(largeur_nom),
            *[self._cellule_etudiant(n, l, largeur_nom) for n, l in enumerate(lignes, start=1)],
        ])
        colonnes_dates = [
            ft.Column(spacing=2, controls=[
                self._entete_date(col.date, col.heure if sum(c.date == col.date for c in fiche.colonnes) > 1 else ""),
                *[self._pastille_cellule(l, l.cellules[i]) for l in lignes],
            ])
            for i, col in enumerate(fiche.colonnes)
        ]
        if self._dates_tiennent(len(colonnes_dates), largeur_nom):
            # peu de dates : les totaux restent juste à côté des pastilles
            dates = ft.Row(key="dates-fiche", spacing=2, vertical_alignment=ft.CrossAxisAlignment.START,
                           controls=colonnes_dates)
        else:
            # beaucoup de dates : elles défilent, noms et totaux restent visibles
            dates = ft.Row(key="dates-fiche", expand=True, scroll=ft.ScrollMode.AUTO, spacing=2,
                           vertical_alignment=ft.CrossAxisAlignment.START, controls=colonnes_dates)
        droite = ft.Column(spacing=2, controls=[
            self._entete_totaux(),
            *[self._totaux(l) for l in lignes],
        ])
        return ft.Row(
            key="tableau-fiche",
            spacing=Espaces.S,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[gauche, dates, droite],
        )

    @staticmethod
    def _entete(largeur: int, contenu: ft.Control) -> ft.Container:
        return ft.Container(
            width=largeur, height=HAUTEUR_LIGNE - 8, bgcolor=Couleurs.PRIMAIRE_PALE,
            border_radius=Rayons.PETIT + 2, alignment=ft.Alignment.CENTER, content=contenu,
        )

    def _entete_gauche(self, largeur_nom: int) -> ft.Control:
        texte = lambda t, al: ft.Text(t, size=12.5, weight=ft.FontWeight.BOLD, color=Couleurs.PRIMAIRE,  # noqa: E731
                                      text_align=al)
        return ft.Row(spacing=2, controls=[
            self._entete(LARGEUR_NUMERO, texte("N°", ft.TextAlign.CENTER)),
            self._entete(largeur_nom, ft.Container(padding=ft.Padding.symmetric(horizontal=Espaces.S),
                                                   alignment=ft.Alignment.CENTER_LEFT,
                                                   content=texte("Étudiant", ft.TextAlign.START))),
        ])

    def _entete_date(self, date: str, heure: str = "") -> ft.Control:
        complete = export_fiche.date_courte(date)          # 05/10/2026
        jour_mois, annee = complete[:5], complete[6:]
        return ft.Container(
            tooltip=complete,
            content=self._entete(LARGEUR_DATE, ft.Column(
                spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[
                    ft.Text(jour_mois, size=13, weight=ft.FontWeight.BOLD, color=Couleurs.PRIMAIRE),
                    ft.Text(heure or annee, size=10.5, color=Couleurs.TEXTE_DOUX),
                ],
            )),
        )

    def _entete_totaux(self) -> ft.Control:
        def titre(t, couleur):
            return self._entete(LARGEUR_TOTAL, ft.Text(t, size=12.5, weight=ft.FontWeight.BOLD, color=couleur))
        return ft.Row(spacing=2, controls=[
            titre("P", Couleurs.SUCCES), titre("R", Couleurs.AVERTISSEMENT), titre("A", Couleurs.DANGER),
            self._entete(LARGEUR_TAUX, ft.Text("Taux", size=12.5, weight=ft.FontWeight.BOLD,
                                               color=Couleurs.PRIMAIRE)),
        ])

    def _cellule_etudiant(self, n: int, l: LigneEtudiant, largeur_nom: int) -> ft.Control:
        pair = n % 2 == 0
        fond = Couleurs.FOND if pair else Couleurs.CARTE
        nom_complet = f"{l.nom} {l.prenom}"
        return ft.Row(spacing=2, controls=[
            ft.Container(width=LARGEUR_NUMERO, height=HAUTEUR_LIGNE, bgcolor=fond,
                         border_radius=Rayons.PETIT + 2, alignment=ft.Alignment.CENTER,
                         content=ft.Text(str(n), size=12.5, color=Couleurs.TEXTE_DOUX)),
            ft.Container(
                key=f"etudiant-{l.etudiant_id}", width=largeur_nom, height=HAUTEUR_LIGNE, bgcolor=fond,
                border_radius=Rayons.PETIT + 2, padding=ft.Padding.symmetric(horizontal=Espaces.S),
                alignment=ft.Alignment.CENTER_LEFT, tooltip=f"{nom_complet} — {l.matricule}",
                content=ft.Column(spacing=1, tight=True, alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.Text(nom_complet, size=13, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE,
                            no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(l.matricule, size=11, color=Couleurs.TEXTE_DOUX, no_wrap=True),
                ]),
            ),
        ])

    def _pastille_cellule(self, l: LigneEtudiant, c: CellulePresence) -> ft.Control:
        couleur = COULEURS[c.statut]
        manuel = c.source == "manuel"
        lettre = [ft.Text(LETTRES[c.statut], size=14, weight=ft.FontWeight.BOLD, color=couleur)]
        if manuel:
            lettre.append(ft.Icon(ft.Icons.EDIT_OUTLINED, size=10, color=couleur))
        corps: list[ft.Control] = [ft.Row(tight=True, spacing=3, alignment=ft.MainAxisAlignment.CENTER,
                                          controls=lettre)]
        if c.statut == RETARD and c.minutes_retard:
            corps.append(ft.Text(f"{c.minutes_retard} min", size=10, weight=ft.FontWeight.W_600, color=couleur))

        if c.statut == NON_EVALUE:
            aide = "Non évalué : exclu du taux. Cliquez pour saisir un statut."
        elif c.implicite:
            aide = "Aucune présence enregistrée : affiché absent. Cliquez pour corriger."
        else:
            aide = f"{libelle_statut(c.statut, c.minutes_retard)}"
            aide += " — modifié manuellement" if manuel else " — badge"
            aide += ". Cliquez pour corriger."
        # heures de badgeage sous la pastille ; « … » tant que la sortie n'est pas badgée
        heures = f"{c.heure_entree} – {c.heure_sortie or '…'}" if c.heure_entree else None
        pastille = ft.Container(
                key=f"cellule-{l.etudiant_id}-{c.rapport_id}",
                ink=True,
                tooltip=aide,
                on_click=lambda e, ligne=l, cellule=c: self._ouvrir_modification(ligne, cellule),
                width=LARGEUR_DATE - 18, height=HAUTEUR_LIGNE - (22 if heures else 8), border_radius=Rayons.MOYEN,
                bgcolor=teinte(couleur, 0.07 if c.implicite else 0.14),
                border=ft.Border.all(1, teinte(couleur, 0.3 if c.implicite else 0.45)),
                alignment=ft.Alignment.CENTER,
                content=ft.Column(spacing=0, tight=True, alignment=ft.MainAxisAlignment.CENTER,
                                  horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=corps),
        )
        contenu: ft.Control = pastille
        if heures:
            contenu = ft.Column(
                spacing=1, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[pastille, ft.Text(heures, size=10.5, color=Couleurs.TEXTE_DOUX, no_wrap=True)],
            )
        return ft.Container(
            width=LARGEUR_DATE, height=HAUTEUR_LIGNE, alignment=ft.Alignment.CENTER, content=contenu)

    def _totaux(self, l: LigneEtudiant) -> ft.Control:
        def nombre(valeur: int, couleur: str):
            return ft.Container(width=LARGEUR_TOTAL, height=HAUTEUR_LIGNE, alignment=ft.Alignment.CENTER,
                                content=ft.Text(str(valeur), size=13.5, weight=ft.FontWeight.W_600,
                                                color=couleur))
        return ft.Row(key=f"totaux-{l.etudiant_id}", spacing=2, controls=[
            nombre(l.nb_present, Couleurs.SUCCES),
            nombre(l.nb_retard, Couleurs.AVERTISSEMENT),
            nombre(l.nb_absent, Couleurs.DANGER),
            ft.Container(width=LARGEUR_TAUX, height=HAUTEUR_LIGNE, alignment=ft.Alignment.CENTER,
                         content=ft.Text(export_fiche.texte_taux(l), size=13, weight=ft.FontWeight.BOLD,
                                         color=Couleurs.TEXTE)),
        ])

    # ---------- fenêtre de correction -------------------------------------------------------
    def _ouvrir_modification(self, l: LigneEtudiant, c: CellulePresence) -> None:
        date = next(col.date for col in self.fiche.colonnes if col.rapport_id == c.rapport_id)
        self._edition = {"ligne": l, "cellule": c, "statut": c.statut}
        self.champ_minutes.value = str(c.minutes_retard) if c.statut == RETARD and c.minutes_retard else ""
        self.champ_motif.value = ""
        self._montrer_erreur(None)
        self._rafraichir_choix()

        contenu = ft.Container(width=380, content=ft.Column(
            tight=True, spacing=Espaces.M,
            controls=[
                ft.Column(spacing=2, tight=True, controls=[
                    ft.Text(f"{l.nom} {l.prenom}", size=14.5, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                    ft.Text(f"{l.matricule}  •  séance du {export_fiche.date_courte(date)}", size=12,
                            color=Couleurs.TEXTE_DOUX),
                    ft.Text(f"Actuellement : {libelle_statut(c.statut, c.minutes_retard)}", size=12,
                            color=Couleurs.TEXTE_DOUX),
                ]),
                self.choix_statut,
                self.champ_minutes,
                self.champ_motif,
                self.texte_erreur,
            ],
        ))
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Modifier la présence", weight=ft.FontWeight.BOLD),
            content=contenu,
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            actions=[
                ft.TextButton("Annuler", key="annuler-modification", on_click=lambda e: self.page.pop_dialog()),
                ft.Button(key="enregistrer-modification", content=ft.Text("Enregistrer"),
                          on_click=lambda e: self._valider_modification(),
                          style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE)),
            ],
        ))

    def _choisir_statut(self, statut: str) -> None:
        if self._edition is None:
            return
        self._edition["statut"] = statut
        self._montrer_erreur(None)
        self._rafraichir_choix()
        self.page.update()

    def _rafraichir_choix(self) -> None:
        actuel = self._edition["statut"] if self._edition else None
        self.choix_statut.controls = [self._choix(s, s == actuel) for s in (PRESENT, RETARD, ABSENT)]
        self.champ_minutes.visible = actuel == RETARD

    def _choix(self, statut: str, actif: bool) -> ft.Control:
        couleur = COULEURS[statut]
        return ft.Container(
            key=f"choix-{statut}",
            ink=True,
            on_click=lambda e, s=statut: self._choisir_statut(s),
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            border_radius=20,
            bgcolor=couleur if actif else Couleurs.CARTE,
            border=ft.Border.all(1, couleur if actif else Couleurs.BORDURE),
            content=ft.Row(tight=True, spacing=6, controls=[
                ft.Text(LETTRES[statut], size=13, weight=ft.FontWeight.BOLD,
                        color=Couleurs.BLANC if actif else couleur),
                ft.Text(LIBELLES[statut], size=13, weight=ft.FontWeight.W_600,
                        color=Couleurs.BLANC if actif else Couleurs.TEXTE),
            ]),
        )

    def _montrer_erreur(self, message: str | None) -> None:
        self.texte_erreur.value = message or ""
        self.texte_erreur.visible = bool(message)

    def _valider_modification(self) -> None:
        if self._edition is None:
            return
        l, c, statut = self._edition["ligne"], self._edition["cellule"], self._edition["statut"]
        minutes = None
        if statut == RETARD:
            saisie = (self.champ_minutes.value or "").strip()
            if not saisie.isdigit():
                self._montrer_erreur("Saisissez un nombre entier de minutes (1 à 600).")
                self.page.update()
                return
            minutes = int(saisie)
        try:
            modifie = self.controller.modifier_presence(
                self.id_seance, c.rapport_id, l.etudiant_id, statut, minutes, self.champ_motif.value)
        except ValueError as erreur:
            self._montrer_erreur(str(erreur))
            self.page.update()
            return
        except Exception as erreur:  # noqa: BLE001 - affichée à l'utilisateur
            self._montrer_erreur(f"Enregistrement impossible : {erreur}")
            self.page.update()
            return

        self.page.pop_dialog()
        self._edition = None
        self._recharger()
        if modifie:
            afficher_bandeau(self.bandeau, f"Présence de {l.nom} {l.prenom} modifiée : "
                                           f"{libelle_statut(statut, minutes)}.", succes=True)
        else:
            afficher_bandeau(self.bandeau, "Aucun changement : le statut est le même.", succes=True)
        self.page.update()

    # ---------- historique ------------------------------------------------------------------
    def _ouvrir_historique(self) -> None:
        try:
            entrees = self.controller.charger_journal(self.id_seance)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Historique indisponible : {erreur}", succes=False)
            self.page.update()
            return

        if not entrees:
            corps: ft.Control = etat_vide(ft.Icons.HISTORY, "Aucune modification enregistrée.")
        else:
            corps = ft.Column(key="liste-historique", spacing=Espaces.S, scroll=ft.ScrollMode.AUTO,
                              controls=[self._ligne_historique(e) for e in entrees])
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Historique des modifications", weight=ft.FontWeight.BOLD),
            content=ft.Container(width=520, height=380, content=corps),
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            actions=[ft.TextButton("Fermer", key="fermer-historique", on_click=lambda e: self.page.pop_dialog())],
        ))

    @staticmethod
    def _ligne_historique(e) -> ft.Control:
        changement = (f"{libelle_statut(e.ancien_statut, e.ancien_minutes)}  →  "
                      f"{libelle_statut(e.nouveau_statut, e.nouveau_minutes)}")
        par = f"par {e.enseignant}" if e.enseignant else "par un enseignant"
        detail = f"{e.date_modification}  •  {par}" + (f"  •  Motif : {e.motif}" if e.motif else "")
        return ft.Container(
            padding=Espaces.M - 4, bgcolor=Couleurs.FOND, border_radius=Rayons.MOYEN,
            border=ft.Border.all(1, Couleurs.BORDURE),
            content=ft.Column(spacing=2, tight=True, controls=[
                ft.Text(f"{e.nom} {e.prenom}  •  séance du {export_fiche.date_courte(e.date_seance)}",
                        size=13, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                ft.Text(changement, size=12.5, weight=ft.FontWeight.W_600, color=Couleurs.PRIMAIRE),
                ft.Text(detail, size=11.5, color=Couleurs.TEXTE_DOUX),
            ]),
        )

    # ---------- séance d'aujourd'hui --------------------------------------------------------
    def _demander_seance_du_jour(self) -> None:
        confirmer(
            self.page, "Ajouter la séance d'aujourd'hui ?",
            "Une colonne à la date d'aujourd'hui sera créée. Les étudiants y sont absents tant que "
            "vous ne les avez pas corrigés.",
            self._ajouter_seance_du_jour, libelle_ok="Ajouter",
        )

    def _ajouter_seance_du_jour(self) -> None:
        try:
            self.controller.ajouter_seance_du_jour(self.id_seance)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Ajout impossible : {erreur}", succes=False)
            self.page.update()
            return
        self._recharger()
        afficher_bandeau(self.bandeau, "La séance d'aujourd'hui est disponible dans le tableau.", succes=True)
        self.page.update()

    # ---------- export ----------------------------------------------------------------------
    def _exporter(self, format_fichier: str) -> None:
        """Exporte TOUTE la fiche (indépendamment de la recherche)."""
        if self.fiche is None:
            return
        try:
            maintenant = datetime.now()
            if format_fichier == "xlsx":
                contenu = export_fiche.exporter_excel(self.fiche, maintenant)
            else:
                contenu = export_fiche.exporter_pdf(self.fiche, maintenant)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
            self.page.update()
            return
        self.page.run_task(self._enregistrer_fichier, export_fiche.nom_fichier(self.fiche, format_fichier), contenu)

    async def _enregistrer_fichier(self, nom: str, contenu: bytes) -> None:
        try:
            await self.telechargeur.enregistrer(nom, contenu, titre_dialogue="Enregistrer la fiche de présence")
            afficher_bandeau(self.bandeau, f"Le fichier « {nom} » est prêt : vérifiez vos téléchargements.",
                             succes=True)
        except Exception as erreur:  # noqa: BLE001
            afficher_bandeau(self.bandeau, f"Export impossible : {erreur}", succes=False)
        self.page.update()


def creer_fiche_presence(
    page: ft.Page,
    id_seance: int,
    id_enseignant: int,
    on_retour: Callable[[], None] | None = None,
) -> ft.Control:
    return FichePresenceView(page, id_seance, id_enseignant, on_retour).racine
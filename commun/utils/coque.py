"""Structure principale commune : sidebar rétractable + barre supérieure + zone centrale dynamique.

Aucune logique métier : la coque affiche les sections qu'on lui donne (voir Section) et délègue la
déconnexion. Elle est partagée par les deux applications pour garder la même identité visuelle.

Comportement responsive (largeur de la fenêtre) :
  bureau   (>= 1100 px) : sidebar dépliée par défaut ;
  tablette (>= 768 px)  : sidebar repliée (icônes) par défaut ;
  mobile   (< 768 px)   : sidebar masquée, ouverte en tiroir par le bouton menu.
Le bouton menu de la barre supérieure replie / déplie la sidebar (ou ouvre le tiroir sur mobile).
"""
from __future__ import annotations

from typing import Callable

import flet as ft

from commun.utils.composants import confirmer, pastille_logo
from commun.utils.navigation import Section, grouper, valider_sections
from commun.utils.theme import Couleurs, Espaces, Rayons, degrade_marque, mode_ecran

LARGEUR_DEPLIEE = 268
LARGEUR_REPLIEE = 76
HAUTEUR_BARRE = 72
BLANC_DOUX = ft.Colors.with_opacity(0.72, Couleurs.BLANC)


def ecran_en_preparation(section: Section) -> ft.Control:
    """Écran neutre d'une section pas encore migrée : aucune donnée, aucun bouton."""
    corps = [
        pastille_logo(section.icone, 72),
        ft.Text(section.titre, size=22, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, text_align=ft.TextAlign.CENTER),
        ft.Text("Cette section sera migrée à une prochaine étape.", size=14, color=Couleurs.TEXTE_DOUX, text_align=ft.TextAlign.CENTER),
    ]
    if section.perimetre:
        corps += [ft.Divider(height=Espaces.M, color=Couleurs.BORDURE),
                  ft.Text("Périmètre prévu", size=12, weight=ft.FontWeight.W_600, color=Couleurs.PRIMAIRE),
                  ft.Text(section.perimetre, size=13, color=Couleurs.TEXTE, text_align=ft.TextAlign.CENTER)]
    return ft.Container(
        expand=True, alignment=ft.Alignment.CENTER,
        content=ft.Container(
            width=460, padding=Espaces.XL, bgcolor=Couleurs.CARTE, border_radius=Rayons.GRAND, border=ft.Border.all(1, Couleurs.BORDURE),
            content=ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=Espaces.M, tight=True, controls=corps)),
    )


class CoquePrincipale:
    def __init__(
        self, page: ft.Page, *, nom_systeme: str, role: str, nom_utilisateur: str,
        sections: tuple[Section, ...], on_deconnexion: Callable[[], None], section_initiale: str | None = None,
    ):
        valider_sections(sections)
        self._page, self._sections = page, tuple(sections)
        self._nom_systeme, self._role, self._nom_utilisateur = nom_systeme, role, nom_utilisateur
        self._on_deconnexion = on_deconnexion
        self._cle_active = section_initiale or self._sections[0].cle
        self._section(self._cle_active)                   # valide la clé
        self._replie_utilisateur: bool | None = None      # choix explicite de l'utilisateur (None = défaut selon l'écran)
        self._tiroir_ouvert = False
        self._mode = mode_ecran(page.width)
        self._cadre_sidebar = ft.Container()
        self._cadre_barre = ft.Container()
        self._commutateur = ft.AnimatedSwitcher(content=ft.Container(), transition=ft.AnimatedSwitcherTransition.FADE,
                                                duration=180, expand=True)
        self._racine = ft.Container(expand=True, bgcolor=Couleurs.FOND)

    # ---------- état -------------------------------------------------------------
    @property
    def section_active(self) -> Section:
        return self._section(self._cle_active)

    @property
    def replie(self) -> bool:
        if self._mode == "mobile":
            return False                      # le tiroir est toujours déplié
        return self._replie_utilisateur if self._replie_utilisateur is not None else self._mode == "tablette"

    @property
    def tiroir_ouvert(self) -> bool:
        return self._tiroir_ouvert

    def _section(self, cle: str) -> Section:
        for s in self._sections:
            if s.cle == cle:
                return s
        raise KeyError(f"Section inconnue : {cle}")

    # ---------- actions ---------------------------------------------------------------
    def naviguer(self, cle: str) -> None:
        self._section(cle)
        self._cle_active = cle
        self._tiroir_ouvert = False
        self._rafraichir()

    def basculer_menu(self, e=None) -> None:
        if self._mode == "mobile":
            self._tiroir_ouvert = not self._tiroir_ouvert
        else:
            self._replie_utilisateur = not self.replie
        self._rafraichir()

    def fermer_tiroir(self, e=None) -> None:
        self._tiroir_ouvert = False
        self._rafraichir()

    def demander_deconnexion(self, e=None) -> None:
        self._tiroir_ouvert = False
        confirmer(self._page, "Déconnexion", "Êtes-vous sûr de vouloir vous déconnecter ?", self._on_deconnexion)

    def redimensionner(self) -> None:
        mode = mode_ecran(self._page.width)
        if mode != self._mode:
            self._mode, self._tiroir_ouvert = mode, False
            self._rafraichir()

    # ---------- construction ------------------------------------------------------------
    def construire(self) -> ft.Control:
        self._remplir()
        return self._racine

    def _rafraichir(self) -> None:
        self._remplir()
        self._page.update()

    def _remplir(self) -> None:
        section = self.section_active
        self._cadre_sidebar.content = self._sidebar()
        self._cadre_sidebar.width = LARGEUR_REPLIEE if self.replie else LARGEUR_DEPLIEE
        self._cadre_sidebar.animate = ft.Animation(180, ft.AnimationCurve.EASE_OUT)
        self._cadre_barre.content = self._barre_superieure(section)
        vue = section.fabrique(self._page, self.naviguer) if section.fabrique else ecran_en_preparation(section)
        self._commutateur.content = ft.Container(key=f"vue-{section.cle}", content=vue, expand=True)

        zone_principale = ft.Column(spacing=0, expand=True, controls=[
            self._cadre_barre,
            ft.Container(expand=True, padding=Espaces.M if self._mode == "mobile" else Espaces.L, content=self._commutateur),
        ])
        if self._mode == "mobile":
            couches = [zone_principale]
            if self._tiroir_ouvert:
                couches += [ft.Container(expand=True, bgcolor=ft.Colors.with_opacity(0.45, "#0F172A"), on_click=self.fermer_tiroir, key="voile-tiroir"),
                            ft.Container(content=self._sidebar(), width=LARGEUR_DEPLIEE, bgcolor=Couleurs.MARINE, key="tiroir")]
            self._racine.content = ft.Stack(expand=True, controls=couches)
        else:
            self._racine.content = ft.Row(spacing=0, expand=True, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                                          controls=[self._cadre_sidebar, zone_principale])

    # ---------- sidebar ----------------------------------------------------------------------
    def _entete(self, replie: bool) -> ft.Control:
        """Logo et nom du système en haut du menu."""
        return ft.Container(
            height=HAUTEUR_BARRE, padding=ft.Padding.symmetric(horizontal=18 if not replie else 0),
            alignment=ft.Alignment.CENTER if replie else ft.Alignment.CENTER_LEFT,
            content=pastille_logo(taille=40) if replie else ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                pastille_logo(taille=40),
                ft.Column(spacing=1, expand=True, alignment=ft.MainAxisAlignment.CENTER, controls=[
                    ft.Text(self._nom_systeme, size=15, weight=ft.FontWeight.BOLD, color=Couleurs.BLANC, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(self._role, size=11, color=BLANC_DOUX, no_wrap=True)])]),
        )

    def _sidebar(self) -> ft.Control:
        replie = self.replie and self._mode != "mobile"
        entete = self._entete(replie)
        elements: list[ft.Control] = []
        for groupe, sections in grouper(self._sections):
            if groupe and not replie:
                elements.append(ft.Container(padding=ft.Padding(left=14, top=14, right=0, bottom=4),
                                             content=ft.Text(groupe.upper(), size=10.5, weight=ft.FontWeight.W_600,
                                                             color=ft.Colors.with_opacity(0.45, Couleurs.BLANC))))
            elif groupe and replie:
                elements.append(ft.Divider(height=14, color=ft.Colors.with_opacity(0.10, Couleurs.BLANC)))
            elements += [self._element(s, replie) for s in sections]
        pied = ft.Container(padding=ft.Padding(left=12, top=8, right=12, bottom=16), content=ft.Column(spacing=8, controls=[
            ft.Divider(height=1, color=ft.Colors.with_opacity(0.10, Couleurs.BLANC)),
            self._element_action("Déconnexion", ft.Icons.LOGOUT, self.demander_deconnexion, replie, cle="nav-deconnexion"),
        ]))
        return ft.Container(bgcolor=Couleurs.MARINE, expand=True, content=ft.Column(spacing=0, expand=True, controls=[
            entete,
            ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=12), content=ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, controls=elements)),
            pied,
        ]))

    def _element(self, section: Section, replie: bool) -> ft.Control:
        actif = section.cle == self._cle_active
        couleur = Couleurs.BLANC if actif else BLANC_DOUX
        contenu: list[ft.Control] = [ft.Icon(section.icone, color=couleur, size=22)]
        if not replie:
            contenu.append(ft.Text(section.libelle, size=14, color=couleur, weight=ft.FontWeight.W_600 if actif else ft.FontWeight.W_500,
                                   no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, expand=True))
        return self._conteneur_element(contenu, replie, actif, lambda e, c=section.cle: self.naviguer(c),
                                       infobulle=section.libelle if replie else None, cle=f"nav-{section.cle}")

    def _element_action(self, libelle: str, icone: ft.IconData, action: Callable, replie: bool, *, cle: str) -> ft.Control:
        couleur = "#FCA5A5"      # rouge clair : action sortante
        contenu: list[ft.Control] = [ft.Icon(icone, color=couleur, size=22)]
        if not replie:
            contenu.append(ft.Text(libelle, size=14, color=couleur, weight=ft.FontWeight.W_500, expand=True))
        return self._conteneur_element(contenu, replie, False, action, infobulle=libelle if replie else None, cle=cle)

    def _conteneur_element(self, contenu, replie, actif, on_click, *, infobulle, cle) -> ft.Container:
        def survol(e):
            if not actif:
                e.control.bgcolor = ft.Colors.with_opacity(0.08, Couleurs.BLANC) if e.data in (True, "true") else None
                e.control.update()
        return ft.Container(
            key=cle, height=46, border_radius=Rayons.MOYEN, tooltip=infobulle, on_click=on_click, on_hover=survol, ink=True,
            padding=ft.Padding.symmetric(horizontal=0 if replie else 14), alignment=ft.Alignment.CENTER if replie else ft.Alignment.CENTER_LEFT,
            gradient=degrade_marque() if actif else None,
            shadow=ft.BoxShadow(blur_radius=14, color=ft.Colors.with_opacity(0.35, Couleurs.PRIMAIRE), offset=ft.Offset(0, 4)) if actif else None,
            content=ft.Row(spacing=14, controls=contenu, alignment=ft.MainAxisAlignment.CENTER if replie else ft.MainAxisAlignment.START,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

    # ---------- barre supérieure ---------------------------------------------------------------
    def _barre_superieure(self, section: Section) -> ft.Control:
        mobile = self._mode == "mobile"
        icone_menu = ft.Icons.MENU if (mobile and not self._tiroir_ouvert) or (not mobile and self.replie) else ft.Icons.MENU_OPEN
        titre = ft.Column(spacing=1, expand=True, alignment=ft.MainAxisAlignment.CENTER, controls=[
            ft.Text(section.titre, size=18 if mobile else 21, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, key="titre-section"),
            *([] if mobile or not section.sous_titre else [ft.Text(section.sous_titre, size=12.5, color=Couleurs.TEXTE_DOUX, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)]),
        ])
        initiale = (self._nom_utilisateur[:1] or "?").upper()
        avatar = ft.Container(width=40, height=40, border_radius=20, gradient=degrade_marque(), alignment=ft.Alignment.CENTER,
                              content=ft.Text(initiale, color=Couleurs.BLANC, weight=ft.FontWeight.BOLD, size=16))
        profil = [avatar]
        if self._mode != "mobile":
            profil.append(ft.Column(spacing=0, alignment=ft.MainAxisAlignment.CENTER, controls=[
                ft.Text(self._nom_utilisateur, size=13.5, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE, key="profil-nom"),
                ft.Text(self._role, size=11.5, color=Couleurs.TEXTE_DOUX)]))
        return ft.Container(
            height=HAUTEUR_BARRE, bgcolor=Couleurs.CARTE, border=ft.Border(bottom=ft.BorderSide(1, Couleurs.BORDURE)),
            padding=ft.Padding.symmetric(horizontal=Espaces.S + 4 if mobile else Espaces.L),
            content=ft.Row(spacing=Espaces.S + 4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.IconButton(icone_menu, icon_color=Couleurs.TEXTE, tooltip="Menu", on_click=self.basculer_menu, key="bouton-menu"),
                titre,
                ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=profil),
                ft.IconButton(ft.Icons.LOGOUT, icon_color=Couleurs.TEXTE_DOUX, tooltip="Déconnexion", on_click=self.demander_deconnexion, key="bouton-deconnexion"),
            ]),
        )

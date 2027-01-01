"""Écran générique partagé (Administrateur et Responsable) : liste filtrable + formulaire (ajout, modification), suppression confirmée,
actions par ligne, import CSV/Excel avec aperçu (UC05) et export PDF/Excel des lignes affichées (UC04).

Chaque section décrit son écran par une ConfigListe (voir app_admin/controllers/) ; cet écran n'appelle que les
fonctions qu'on lui donne et n'accède jamais à la base.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Protocol

import flet as ft

from commun.metier import Apercu, ErreurMetier
from commun.utils.boutons_export import bouton_ajout, bouton_import, boutons_export
from commun.utils.composants import afficher_bandeau, bandeau_message, confirmer, etat_vide, masquer_bandeau
from commun.utils.export import vers_excel, vers_pdf
from commun.utils.import_fichier import FichierIllisible, lire_tableau, normaliser
from commun.utils.theme import Couleurs, Espaces, Rayons, ombre_carte

journal = logging.getLogger(__name__)
LIGNES_AFFICHEES_MAX = 500
MSG_INATTENDU = "L'opération a échoué (erreur inattendue). Réessayez ; si le problème persiste, vérifiez la base de données."



class ContexteEcran(Protocol):
    """Ce dont un écran générique a besoin : le compte connecté et un signal d'activité (ES-05)."""
    compte: Any

    def toucher(self) -> None: ...


class MessageDialogue(str):
    """Message à afficher dans une fenêtre (texte sélectionnable, ex. clé d'un point de contrôle) plutôt qu'en bandeau."""


@dataclass(frozen=True)
class Colonne:
    cle: str
    titre: str


@dataclass(frozen=True)
class Champ:
    cle: str
    etiquette: str
    type: str = "texte"                  # texte | mot_de_passe | liste | cases
    options: Callable[[dict | None], list[tuple]] | None = None    # (valeur, libellé) ; reçoit la ligne modifiée (None = ajout)
    aide: str = ""
    creation_seulement: bool = False     # ex. mot de passe initial
    facultatif: bool = False


@dataclass(frozen=True)
class Action:
    libelle: str
    icone: ft.IconData
    executer: Callable[[dict], str]
    confirmation: Callable[[dict], str] | None = None
    visible: Callable[[dict], bool] = lambda ligne: True


@dataclass(frozen=True)
class Filtre:
    cle: str
    etiquette: str
    options: Callable[[], list[tuple[str, str]]] | None = None    # None = champ texte libre
    aide: str = ""
    largeur: int = 190


@dataclass(frozen=True)
class ConfigImport:
    analyser: Callable[[list[dict]], Apercu]
    importer: Callable[[Apercu], str]
    colonnes: str                        # rappel du format attendu


@dataclass
class ConfigListe:
    nom: str                             # titre de la liste et des exports
    colonnes: tuple[Colonne, ...]
    charger: Callable[[dict], list[dict]]           # reçoit {"texte": ..., <filtres>}
    champs: tuple[Champ, ...] = ()
    creer: Callable[[dict], str] | None = None
    modifier: Callable[[dict, dict], str] | None = None
    supprimer: Callable[[dict], str] | None = None
    confirmation_suppression: Callable[[dict], str] = lambda ligne: "Confirmez-vous la suppression ?"
    actions: tuple[Action, ...] = ()
    filtres: tuple[Filtre, ...] = ()
    importer: ConfigImport | None = None
    exporter: bool = True
    recherche: str | None = "Rechercher..."
    libelle_ajout: str = "Ajouter"
    libelle_modifier: str = "Modifier"
    icone_modifier: ft.IconData = ft.Icons.EDIT_OUTLINED
    vide: str = "Aucun résultat"
    titre_formulaire: Callable[[dict | None], str] = lambda ligne: "Modifier" if ligne else "Ajouter"
    boutons: tuple[Callable[[], ft.Control], ...] = ()   # boutons propres à l'écran, après les exports


class EcranListe:
    def __init__(self, page: ft.Page, contexte: ContexteEcran, config: ConfigListe):
        self._page, self._ctx, self.config = page, contexte, config
        self.lignes: list[dict] = []
        self.bandeau = bandeau_message()
        self.recherche = ft.TextField(hint_text=config.recherche, prefix_icon=ft.Icons.SEARCH, dense=True, width=230, text_size=13,
                                      border_radius=Rayons.PETIT + 2, on_change=lambda e: self.actualiser(),
                                      visible=config.recherche is not None)
        self.filtres: dict[str, ft.Control] = {}
        for f in config.filtres:
            if f.options is None:
                self.filtres[f.cle] = ft.TextField(label=f.etiquette, hint_text=f.aide, dense=True, text_size=13, width=min(f.largeur, 160),
                                                   border_radius=Rayons.PETIT + 2, on_submit=lambda e: self.actualiser(),
                                                   on_blur=lambda e: self.actualiser())
            else:
                self.filtres[f.cle] = ft.Dropdown(label=f.etiquette, width=min(f.largeur, 160), dense=True, text_size=13, value="", editable=True, enable_filter=True,
                                                  options=[ft.DropdownOption(key="", text="Tous")] +
                                                          [ft.DropdownOption(key=str(v), text=t) for v, t in f.options()],
                                                  on_select=lambda e: self.actualiser())
        self.compteur = ft.Text("", size=12.5, color=Couleurs.TEXTE_DOUX)
        self.zone_tableau = ft.Container()
        self.actualiser(mettre_a_jour=False)

    # ---------- données -------------------------------------------------------------------------------
    def valeurs_filtres(self) -> dict:
        return {"texte": (self.recherche.value or "").strip(), **{c: (ctrl.value or "").strip() for c, ctrl in self.filtres.items()}}

    def actualiser(self, mettre_a_jour: bool = True) -> None:
        try:
            self.lignes = self.config.charger(self.valeurs_filtres())
        except ErreurMetier as e:
            self.lignes = []
            afficher_bandeau(self.bandeau, str(e), succes=False)
        except Exception:
            journal.exception("Chargement de %s", self.config.nom)
            self.lignes = []
            afficher_bandeau(self.bandeau, "Impossible de charger les données. Vérifiez que la base est disponible puis réessayez.", succes=False)
        n = len(self.lignes)
        self.compteur.value = f"{n} résultat{'s' if n > 1 else ''}" + (f" (les {LIGNES_AFFICHEES_MAX} premiers sont affichés)" if n > LIGNES_AFFICHEES_MAX else "")
        self.zone_tableau.content = self._tableau()
        if mettre_a_jour:
            self._page.update()

    def donnees_export(self) -> tuple[str, list[str], list[list]]:
        cols = self.config.colonnes
        return self.config.nom, [c.titre for c in cols], [[l.get(c.cle) for c in cols] for l in self.lignes]

    # ---------- exécution commune (traçabilité de l'activité, messages) ----------------------------------
    def executer(self, fonction: Callable, *args) -> bool:
        self._ctx.toucher()
        masquer_bandeau(self.bandeau)
        try:
            message = fonction(*args)
        except ErreurMetier as e:
            afficher_bandeau(self.bandeau, str(e), succes=False)
            self._page.update()
            return False
        except Exception:
            journal.exception("Action sur %s", self.config.nom)
            afficher_bandeau(self.bandeau, MSG_INATTENDU, succes=False)
            self._page.update()
            return False
        if isinstance(message, MessageDialogue):
            self._informer(str(message))
        elif message:
            afficher_bandeau(self.bandeau, message, succes=True)
        self.actualiser()
        return True

    def _informer(self, texte: str) -> None:
        self._page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text("Information", weight=ft.FontWeight.BOLD), shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            content=ft.Text(texte, selectable=True), actions=[ft.TextButton("Fermer", on_click=lambda e: self._page.pop_dialog())]))

    def supprimer(self, ligne: dict) -> None:
        confirmer(self._page, "Suppression", self.config.confirmation_suppression(ligne),
                  lambda: self.executer(self.config.supprimer, ligne), libelle_ok="Supprimer")

    def lancer_action(self, action: Action, ligne: dict) -> None:
        if action.confirmation:
            confirmer(self._page, action.libelle, action.confirmation(ligne), lambda: self.executer(action.executer, ligne))
        else:
            self.executer(action.executer, ligne)

    # ---------- formulaire -------------------------------------------------------------------------------
    def ouvrir_formulaire(self, ligne: dict | None = None) -> "Formulaire":
        self._ctx.toucher()
        formulaire = Formulaire(self, ligne)
        self._page.show_dialog(formulaire.dialogue)
        return formulaire

    # ---------- export (UC04) ----------------------------------------------------------------------------
    def fichier_export(self, format_: str) -> tuple[str, bytes] | None:
        titre, entetes, lignes = self.donnees_export()
        if not lignes:
            return None
        nom = f"{normaliser(titre)}_{datetime.now():%Y%m%d_%H%M}.{'xlsx' if format_ == 'excel' else 'pdf'}"
        return nom, (vers_excel if format_ == "excel" else vers_pdf)(titre, entetes, lignes)

    async def exporter(self, format_: str) -> None:
        self._ctx.toucher()
        try:
            fichier = self.fichier_export(format_)
        except Exception:
            journal.exception("Export %s", self.config.nom)
            afficher_bandeau(self.bandeau, "L'export a échoué. Réessayez.", succes=False)
            self._page.update()
            return
        if fichier is None:
            afficher_bandeau(self.bandeau, "Aucune donnée à exporter : la liste affichée est vide.", succes=False)
            self._page.update()
            return
        try:
            await ft.FilePicker().save_file(file_name=fichier[0], src_bytes=fichier[1])
        except Exception:
            journal.exception("Téléchargement %s", fichier[0])
            afficher_bandeau(self.bandeau, "Le fichier n'a pas pu être téléchargé. Réessayez.", succes=False)
        else:
            afficher_bandeau(self.bandeau, f"Fichier « {fichier[0]} » généré.", succes=True)
        self._page.update()

    # ---------- import (UC05) ----------------------------------------------------------------------------
    def analyser_fichier(self, nom: str, contenu: bytes) -> Apercu:
        return self.config.importer.analyser(lire_tableau(nom, contenu))

    async def importer(self) -> None:
        self._ctx.toucher()
        fichiers = await ft.FilePicker().pick_files(dialog_title="Fichier CSV ou Excel", allowed_extensions=["csv", "xlsx"], with_data=True)
        if not fichiers:
            return
        try:
            apercu = self.analyser_fichier(fichiers[0].name, fichiers[0].bytes or b"")
        except (FichierIllisible, ErreurMetier) as e:
            afficher_bandeau(self.bandeau, f"Import impossible : {e}", succes=False)
            self._page.update()
            return
        self.afficher_apercu(apercu)

    def afficher_apercu(self, apercu: Apercu) -> None:
        details = [ft.Text(f"{len(apercu.valides)} ligne(s) valide(s) à importer", weight=ft.FontWeight.BOLD, color=Couleurs.SUCCES),
                   ft.Text(f"{len(apercu.ignorees)} ligne(s) déjà existante(s), ignorée(s)", color=Couleurs.TEXTE_DOUX),
                   ft.Text(f"{len(apercu.erreurs)} ligne(s) en erreur, non importée(s)", color=Couleurs.DANGER if apercu.erreurs else Couleurs.TEXTE_DOUX)]
        for texte in (apercu.erreurs + apercu.ignorees)[:15]:
            details.append(ft.Text("• " + texte, size=12, selectable=True))
        if len(apercu.erreurs) + len(apercu.ignorees) > 15:
            details.append(ft.Text("…", size=12))
        if apercu.valides:
            premieres = ", ".join(l.get("libelle") or " / ".join(str(v) for v in l.values() if v)[:60] for l in apercu.valides[:3])
            details.append(ft.Text(f"Aperçu : {premieres}{' …' if len(apercu.valides) > 3 else ''}", size=12, color=Couleurs.TEXTE_DOUX))

        def confirmer_import(e):
            self._page.pop_dialog()
            self.executer(self.config.importer.importer, apercu)

        self._page.show_dialog(ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text(f"Importer — {self.config.nom}", weight=ft.FontWeight.BOLD),
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            content=ft.Container(width=520, content=ft.Column(tight=True, spacing=6, controls=details)),
            actions=[ft.TextButton("Annuler", on_click=lambda e: self._page.pop_dialog()),
                     ft.Button(content=ft.Text("Confirmer l'import"), on_click=confirmer_import, disabled=not apercu.valides,
                               style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE))]))

    # ---------- construction -------------------------------------------------------------------------------
    def construire(self) -> ft.Control:
        c = self.config
        outils: list[ft.Control] = []
        if c.importer:
            outils.append(bouton_import(self.importer, f"Importer (CSV ou Excel). Colonnes : {c.importer.colonnes}"))
        if c.exporter:
            async def vers_x(): await self.exporter("excel")
            async def vers_p(): await self.exporter("pdf")
            excel, pdf = boutons_export(lambda: self._page.run_task(vers_x), lambda: self._page.run_task(vers_p))
            outils += [excel, pdf]
        if c.creer:
            outils.append(bouton_ajout(self.ouvrir_formulaire, c.libelle_ajout))
        outils += [fabrique() for fabrique in c.boutons]
        return ft.Column(expand=True, spacing=Espaces.M, controls=[
            self._barre(outils),
            self.bandeau,
            ft.Container(expand=True, bgcolor=Couleurs.CARTE, border_radius=Rayons.GRAND, shadow=ombre_carte(),
                         on_size_change=self._redimensionner, size_change_interval=100,
                         border=ft.Border.all(1, Couleurs.BORDURE), padding=Espaces.M,
                         content=ft.Column(expand=True, spacing=Espaces.S, controls=[
                             ft.Row(controls=[ft.Text(c.nom, size=16, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE, expand=True), self.compteur]),
                             ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, controls=[self.zone_tableau])])),
        ])

    def _barre(self, boutons: list[ft.Control]) -> ft.Control:
        """Recherche et filtres sur toute la largeur disponible, boutons à leur droite."""
        champs = ([self.recherche] if self.config.recherche else []) + list(self.filtres.values())
        # part de la ligne (sur 12) selon le nombre de champs et la largeur de la fenêtre
        part = 12 // max(1, min(len(champs), 4))
        colonnes = {"xs": 12, "sm": 12 if len(champs) == 1 else 6, "md": max(part, 4), "lg": part}
        for champ in champs:
            champ.width = None
        return ft.Row(spacing=Espaces.S, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Container(expand=True, padding=ft.Padding.only(top=6), content=ft.ResponsiveRow(
                spacing=Espaces.S, run_spacing=Espaces.S + 2, controls=[
                    ft.Column(col=colonnes, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                              controls=[champ]) for champ in champs])),
            *boutons])

    def _largeur_naturelle(self, avec_actions: bool) -> float:
        """Estimation de la largeur qu'occupent les colonnes sans étirement."""
        lignes = self.lignes[:LIGNES_AFFICHEES_MAX]
        largeur = sum(28 + 7.5 * max([len(col.titre), *(len(str(l.get(col.cle) or "")) for l in lignes)])
                      for col in self.config.colonnes)
        if avec_actions:
            largeur += 28 + 40 * (bool(self.config.modifier) + bool(self.config.supprimer) + len(self.config.actions))
        return largeur

    def _tient_en_largeur(self, avec_actions: bool) -> bool:
        place = getattr(self, "largeur_carte", 0)
        if not place:                                        # carte pas encore mesurée
            fenetre = self._page.width if isinstance(self._page.width, (int, float)) else 0
            place = (fenetre or 1280) - 360
        return self._largeur_naturelle(avec_actions) <= place

    def _redimensionner(self, e) -> None:
        """Largeur réelle de la carte : change à l'ouverture du menu et avec la fenêtre."""
        avec_actions = bool(self.config.modifier or self.config.supprimer or self.config.actions)
        avant = self._tient_en_largeur(avec_actions)
        self.largeur_carte = e.width - 2 * Espaces.M
        if self.lignes and self._tient_en_largeur(avec_actions) != avant:
            self.zone_tableau.content = self._tableau()
            self._page.update()

    def _tableau(self) -> ft.Control:
        c = self.config
        if not self.lignes:
            return etat_vide(ft.Icons.SEARCH_OFF, c.vide)
        avec_actions = bool(c.modifier or c.supprimer or c.actions)
        colonnes = [ft.DataColumn(ft.Text(col.titre, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)) for col in c.colonnes]
        if avec_actions:
            colonnes.append(ft.DataColumn(ft.Text("Actions", weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)))
        rangees = []
        for ligne in self.lignes[:LIGNES_AFFICHEES_MAX]:
            cellules = [ft.DataCell(ft.Text("" if ligne.get(col.cle) is None else str(ligne.get(col.cle)), size=13, selectable=True))
                        for col in c.colonnes]
            if avec_actions:
                boutons = []
                if c.modifier:
                    boutons.append(ft.IconButton(c.icone_modifier, tooltip=c.libelle_modifier, icon_color=Couleurs.PRIMAIRE,
                                                 on_click=lambda e, l=ligne: self.ouvrir_formulaire(l)))
                for a in c.actions:
                    if a.visible(ligne):
                        boutons.append(ft.IconButton(a.icone, tooltip=a.libelle, icon_color=Couleurs.TEXTE_DOUX,
                                                     on_click=lambda e, a=a, l=ligne: self.lancer_action(a, l)))
                if c.supprimer:
                    boutons.append(ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Supprimer", icon_color=Couleurs.DANGER,
                                                 on_click=lambda e, l=ligne: self.supprimer(l)))
                cellules.append(ft.DataCell(ft.Row(spacing=0, controls=boutons)))
            rangees.append(ft.DataRow(cells=cellules))
        tableau = ft.DataTable(
            columns=colonnes, rows=rangees, heading_row_color=Couleurs.PRIMAIRE_PALE, column_spacing=28,
            data_row_min_height=44, data_row_max_height=64, divider_thickness=0.6)
        if self._tient_en_largeur(avec_actions):
            tableau.expand = True                                    # occupe toute la largeur de la carte
            return ft.Row(controls=[tableau])
        return ft.Row(scroll=ft.ScrollMode.AUTO, controls=[tableau])


class Formulaire:
    """Fenêtre d'ajout / de modification ; les erreurs du service restent affichées dans la fenêtre."""

    def __init__(self, ecran: EcranListe, ligne: dict | None):
        self._ecran, self.ligne = ecran, ligne
        self.bandeau = bandeau_message()
        self.controles: dict[str, ft.Control] = {}
        lignes: list[ft.Control] = []
        for ch in ecran.config.champs:
            if ch.creation_seulement and ligne is not None:
                continue
            valeur = ligne.get(ch.cle) if ligne else None
            if ch.type == "liste":
                ctrl = ft.Dropdown(label=ch.etiquette, value=None if valeur is None else str(valeur), width=440, editable=True, enable_filter=True,
                                   options=[ft.DropdownOption(key=str(v), text=t) for v, t in ch.options(ligne)])
            elif ch.type == "cases":
                choisis = {str(v) for v in (valeur or [])}
                options = ch.options(ligne)
                ctrl = ft.Column(spacing=0, tight=True, controls=[ft.Checkbox(label=t, value=str(v) in choisis, data=v) for v, t in options]
                                 or [ft.Text("Aucun disponible", size=12, color=Couleurs.TEXTE_DOUX)])
                lignes.append(ft.Text(ch.etiquette, size=13, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE))
            else:
                ctrl = ft.TextField(label=ch.etiquette, value="" if valeur is None else str(valeur), password=ch.type == "mot_de_passe",
                                    can_reveal_password=ch.type == "mot_de_passe", hint_text=ch.aide or None, dense=True)
            self.controles[ch.cle] = ctrl
            lignes.append(ctrl)
            if ch.aide and ch.type == "cases":
                lignes.append(ft.Text(ch.aide, size=11.5, color=Couleurs.TEXTE_DOUX))
        self.dialogue = ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text(ecran.config.titre_formulaire(ligne), weight=ft.FontWeight.BOLD),
            shape=ft.RoundedRectangleBorder(radius=Rayons.GRAND),
            content=ft.Container(width=440, content=ft.Column(tight=True, spacing=Espaces.M - 4,
                                                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                                              controls=[*lignes, self.bandeau])),
            actions=[ft.TextButton("Annuler", on_click=lambda e: ecran._page.pop_dialog()),
                     ft.Button(content=ft.Text("Enregistrer"), on_click=lambda e: self.enregistrer(),
                               style=ft.ButtonStyle(color=Couleurs.BLANC, bgcolor=Couleurs.PRIMAIRE))])

    def valeurs(self) -> dict:
        v = {}
        for cle, ctrl in self.controles.items():
            if isinstance(ctrl, ft.Column):
                v[cle] = [c.data for c in ctrl.controls if isinstance(c, ft.Checkbox) and c.value]
            else:
                v[cle] = (ctrl.value or "").strip() if isinstance(ctrl.value, str) or ctrl.value is None else ctrl.value
        return v

    def enregistrer(self) -> bool:
        e, c = self._ecran, self._ecran.config
        e._ctx.toucher()
        try:
            message = c.modifier(self.ligne, self.valeurs()) if self.ligne else c.creer(self.valeurs())
        except ErreurMetier as err:
            afficher_bandeau(self.bandeau, str(err), succes=False)
            e._page.update()
            return False
        except Exception:
            journal.exception("Enregistrement %s", c.nom)
            afficher_bandeau(self.bandeau, MSG_INATTENDU, succes=False)
            e._page.update()
            return False
        e._page.pop_dialog()
        if isinstance(message, MessageDialogue):
            e._informer(str(message))
        else:
            afficher_bandeau(e.bandeau, message, succes=True)
        e.actualiser()
        return True


class EcranOnglets:
    """Plusieurs listes dans une même section, choisies par des boutons (ex. étudiants / enseignants / responsables)."""

    def __init__(self, page: ft.Page, ctx: ContexteEcran, onglets: tuple[tuple[str, str, ft.IconData, Callable[[], EcranListe]], ...]):
        self._page, self._ctx, self._onglets = page, ctx, onglets
        self.boutons = ft.Row(spacing=Espaces.S, wrap=True)
        self.zone = ft.Container(expand=True)
        self.ecran: EcranListe | None = None
        self.choisir(onglets[0][0], mettre_a_jour=False)

    def choisir(self, cle: str, mettre_a_jour: bool = True) -> None:
        self._ctx.toucher()
        self.ecran = next(o[3] for o in self._onglets if o[0] == cle)()
        self.zone.content = self.ecran.construire()
        self.boutons.controls = [
            ft.Button(content=ft.Text(libelle), icon=icone, on_click=lambda e, c=c: self.choisir(c), height=32,
                      style=ft.ButtonStyle(color=Couleurs.BLANC if c == cle else Couleurs.PRIMAIRE, elevation=0,
                                           icon_color=Couleurs.BLANC if c == cle else Couleurs.PRIMAIRE,
                                           bgcolor=Couleurs.PRIMAIRE if c == cle else Couleurs.PRIMAIRE_PALE))
            for c, libelle, icone, _ in self._onglets]
        if mettre_a_jour:
            self._page.update()

    def construire(self) -> ft.Control:
        return ft.Column(expand=True, spacing=Espaces.S, controls=[self.boutons, self.zone])

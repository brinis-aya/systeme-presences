"""Écran des listes d'étudiants : création, niveau et spécialité, gestion des membres."""
from __future__ import annotations

import flet as ft

from app_responsable.services.liste_service import ErreurListe, ListeService
from app_responsable.views.outils import (
    action, bloc_texte, champ, entier, ligne, liste_deroulante, ouvrir_formulaire, recherche, texte,
)
from commun.models.scolarite import ListeEtudiants
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, confirmer, etat_vide, section
from commun.utils.theme import Couleurs, Espaces


class EcranListes:
    def __init__(self, page: ft.Page, service: ListeService):
        self._page, self._service = page, service
        self._bandeau = bandeau_message()
        self._compteur = ft.Text(size=12, color=Couleurs.TEXTE_DOUX)
        self._liste = ft.Column(spacing=Espaces.S, controls=[])
        self._recherche = recherche(lambda e: self._sur_recherche(), "Rechercher une liste, un niveau, une spécialité…")
        self._remplir()

    def construire(self) -> ft.Control:
        contenu = ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=Espaces.S, controls=[self._recherche]),
            ft.Row(alignment=ft.MainAxisAlignment.END, controls=[
                bouton_principal("Ajouter", lambda e: self._ouvrir_formulaire(None), icone=ft.Icons.ADD,
                                 pleine_largeur=False)]),
            self._bandeau, self._compteur, self._liste,
        ])
        return section("Listes", ft.Icons.LIST_ALT_OUTLINED, contenu)

    def _remplir(self) -> None:
        recherche_txt = (self._recherche.value or "").strip()
        listes = self._service.lister(recherche_txt)
        self._compteur.value = f"{len(listes)} liste(s)"
        if listes:
            self._liste.controls = [self._ligne(l) for l in listes]
        elif recherche_txt:
            self._liste.controls = [etat_vide(ft.Icons.LIST_ALT_OUTLINED, "Aucun résultat pour cette recherche.")]
        else:
            self._liste.controls = [etat_vide(ft.Icons.LIST_ALT_OUTLINED, "Aucune liste pour le moment.",
                                              "Utilisez le bouton « Ajouter ».")]

    def _ligne(self, l: ListeEtudiants) -> ft.Control:
        return ligne(
            [bloc_texte(l.nom, f"{l.niveau} · {l.specialite}"),
             texte(f"{l.effectif} étudiant(s)", couleur=Couleurs.TEXTE_DOUX, taille=12)],
            [action(ft.Icons.GROUP_OUTLINED, "Membres", lambda ev, x=l: self._ouvrir_membres(x)),
             action(ft.Icons.EDIT_OUTLINED, "Modifier", lambda ev, x=l: self._ouvrir_formulaire(x)),
             action(ft.Icons.DELETE_OUTLINE, "Supprimer", lambda ev, x=l: self._demander_suppression(x),
                    Couleurs.DANGER)],
        )

    def _sur_recherche(self) -> None:
        self._remplir()
        self._page.update()

    def _apres(self, texte_succes: str) -> None:
        afficher_bandeau(self._bandeau, texte_succes, succes=True)
        self._remplir()

    def _ouvrir_formulaire(self, liste: ListeEtudiants | None) -> None:
        c_nom = champ("Nom de la liste", liste.nom if liste else "", "Ex. M1_ISI", autofocus=True)
        dd_niveau = liste_deroulante("Niveau", [(n.id, n.nom) for n in self._service.niveaux()],
                                     liste.niveau_id if liste else None)
        dd_specialite = liste_deroulante("Spécialité", [(s.id, s.nom) for s in self._service.specialites()],
                                         liste.specialite_id if liste else None)

        def valider() -> str:
            valeurs = dict(nom=c_nom.value or "", niveau_id=entier(dd_niveau.value),
                           specialite_id=entier(dd_specialite.value))
            if liste is None:
                self._service.ajouter(**valeurs)
                return "Liste créée."
            self._service.modifier(liste.id, **valeurs)
            return "Modification enregistrée."

        ouvrir_formulaire(self._page, "Modifier la liste" if liste else "Créer une liste",
                          [c_nom, dd_niveau, dd_specialite], valider, erreurs=ErreurListe, apres=self._apres)

    def _ouvrir_membres(self, liste: ListeEtudiants) -> None:
        page = self._page
        contenu = ft.Column(spacing=Espaces.S, scroll=ft.ScrollMode.AUTO, height=260, controls=[])
        choix = liste_deroulante("Ajouter un étudiant", [], None, expand=True)
        bandeau = bandeau_message()

        def retirer(id_etudiant: int) -> None:
            self._service.retirer_membre(liste, id_etudiant)
            afficher_bandeau(self._bandeau, "Étudiant retiré de la liste.", succes=True)
            self._remplir()
            rafraichir()

        def rafraichir() -> None:
            membres = self._service.membres(liste)
            contenu.controls = [
                ligne([bloc_texte(f"{m.nom} {m.prenom}", m.matricule)],
                      [action(ft.Icons.PERSON_REMOVE_OUTLINED, "Retirer de la liste",
                              lambda ev, i=m.id: retirer(i), Couleurs.DANGER)])
                for m in membres
            ] or [texte("Aucun étudiant dans cette liste.", couleur=Couleurs.TEXTE_DOUX, taille=13)]
            choix.options = [ft.DropdownOption(key=str(e.id), text=f"{e.nom} {e.prenom} ({e.matricule})")
                             for e in self._service.hors_liste(liste)]
            choix.value = None
            page.update()

        def ajouter(ev=None) -> None:
            try:
                self._service.ajouter_membre(liste, entier(choix.value))
            except ErreurListe as erreur:
                afficher_bandeau(bandeau, str(erreur), succes=False)
                page.update()
                return
            afficher_bandeau(bandeau, "Étudiant ajouté à la liste.", succes=True)
            self._remplir()
            rafraichir()

        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Membres — {liste.nom}", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=520, spacing=Espaces.S, controls=[
                ft.Row(spacing=Espaces.S, controls=[choix, bouton_principal("Ajouter", ajouter, pleine_largeur=False)]),
                bandeau, contenu]),
            actions=[ft.TextButton("Fermer", on_click=lambda e: page.pop_dialog())],
        ))
        rafraichir()

    def _demander_suppression(self, liste: ListeEtudiants) -> None:
        def supprimer() -> None:
            try:
                self._service.supprimer(liste)
            except ErreurListe as erreur:
                afficher_bandeau(self._bandeau, str(erreur), succes=False)
            else:
                afficher_bandeau(self._bandeau, f"« {liste.nom} » supprimée.", succes=True)
            self._remplir()
            self._page.update()

        confirmer(self._page, "Supprimer la liste",
                  f"Supprimer la liste « {liste.nom} » ? Ses membres ne sont pas supprimés, seule leur "
                  f"appartenance à la liste disparaît.", supprimer, libelle_ok="Supprimer")


def creer_listes(page: ft.Page, naviguer) -> ft.Control:
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, controls=[EcranListes(page, ListeService()).construire()])

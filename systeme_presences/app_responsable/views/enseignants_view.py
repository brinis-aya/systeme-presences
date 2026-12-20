"""Écran des enseignants : profils, identifiants de connexion, consultation de l'emploi du temps."""
from __future__ import annotations

import flet as ft

from app_responsable.services.enseignant_service import ErreurEnseignant, EnseignantService
from app_responsable.views.outils import action, bloc_texte, champ, ligne, ouvrir_formulaire, recherche
from commun.models.scolarite import Enseignant
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, confirmer, etat_vide, section
from commun.utils.theme import Couleurs, Espaces


class EcranEnseignants:
    def __init__(self, page: ft.Page, service: EnseignantService):
        self._page, self._service = page, service
        self._bandeau = bandeau_message()
        self._compteur = ft.Text(size=12, color=Couleurs.TEXTE_DOUX)
        self._liste = ft.Column(spacing=Espaces.S, controls=[])
        self._recherche = recherche(lambda e: self._sur_recherche(),
                                    "Rechercher un nom, un e-mail, un identifiant…")
        self._remplir()

    def construire(self) -> ft.Control:
        contenu = ft.Column(spacing=Espaces.M, controls=[
            ft.Row(spacing=Espaces.S, controls=[self._recherche]),
            ft.Row(alignment=ft.MainAxisAlignment.END, controls=[
                bouton_principal("Ajouter", lambda e: self._ouvrir_formulaire(None), icone=ft.Icons.ADD,
                                 pleine_largeur=False)]),
            self._bandeau, self._compteur, self._liste,
        ])
        return section("Enseignants", ft.Icons.BADGE_OUTLINED, contenu)

    def _remplir(self) -> None:
        recherche_txt = (self._recherche.value or "").strip()
        enseignants = self._service.lister(recherche_txt)
        self._compteur.value = f"{len(enseignants)} enseignant(s)"
        if enseignants:
            self._liste.controls = [self._ligne(e) for e in enseignants]
        elif recherche_txt:
            self._liste.controls = [etat_vide(ft.Icons.BADGE_OUTLINED, "Aucun résultat pour cette recherche.")]
        else:
            self._liste.controls = [etat_vide(ft.Icons.BADGE_OUTLINED, "Aucun enseignant pour le moment.",
                                              "Utilisez le bouton « Ajouter ».")]

    def _ligne(self, e: Enseignant) -> ft.Control:
        return ligne(
            [bloc_texte(e.nom_complet, f"{e.email} · identifiant : {e.username}")],
            [action(ft.Icons.CALENDAR_MONTH_OUTLINED, "Emploi du temps", lambda ev, x=e: self._emploi_du_temps(x)),
             action(ft.Icons.EDIT_OUTLINED, "Modifier", lambda ev, x=e: self._ouvrir_formulaire(x)),
             action(ft.Icons.DELETE_OUTLINE, "Supprimer", lambda ev, x=e: self._demander_suppression(x),
                    Couleurs.DANGER)],
        )

    def _sur_recherche(self) -> None:
        self._remplir()
        self._page.update()

    def _apres(self, texte: str) -> None:
        afficher_bandeau(self._bandeau, texte, succes=True)
        self._remplir()

    def _ouvrir_formulaire(self, enseignant: Enseignant | None) -> None:
        c_nom = champ("Nom", enseignant.nom if enseignant else "", autofocus=True)
        c_prenom = champ("Prénom", enseignant.prenom if enseignant else "")
        c_email = champ("Adresse e-mail", enseignant.email if enseignant else "")
        c_identifiant = champ("Identifiant de connexion", enseignant.username if enseignant else "")
        c_mdp = champ("Mot de passe", "", "Au moins 6 caractères" + (" — vide = inchangé" if enseignant else ""),
                      mot_de_passe=True)

        def valider() -> str:
            valeurs = dict(nom=c_nom.value or "", prenom=c_prenom.value or "", email=c_email.value or "",
                           username=c_identifiant.value or "")
            if enseignant is None:
                self._service.ajouter(**valeurs, mot_de_passe=c_mdp.value or "")
                return "Enseignant ajouté."
            self._service.modifier(enseignant.id, **valeurs, mot_de_passe=c_mdp.value or "")
            return "Modification enregistrée."

        ouvrir_formulaire(self._page, "Modifier l'enseignant" if enseignant else "Ajouter un enseignant",
                          [c_nom, c_prenom, c_email, c_identifiant, c_mdp], valider,
                          erreurs=ErreurEnseignant, apres=self._apres)

    def _emploi_du_temps(self, enseignant: Enseignant) -> None:
        seances = self._service.emploi_du_temps(enseignant)
        lignes = [ft.Text(f"{s.jour} {s.heure_debut}–{s.heure_fin} · {s.matiere} ({s.type_seance}) · salle {s.salle} "
                          f"· {s.liste}", size=13, color=Couleurs.TEXTE) for s in seances] or [
            ft.Text("Aucune séance planifiée pour cet enseignant.", size=13, color=Couleurs.TEXTE_DOUX)]
        self._page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Emploi du temps — {enseignant.nom_complet}", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=520, height=360, spacing=Espaces.S,
                              scroll=ft.ScrollMode.AUTO, controls=lignes),
            actions=[ft.TextButton("Fermer", on_click=lambda e: self._page.pop_dialog())],
        ))

    def _demander_suppression(self, enseignant: Enseignant) -> None:
        def supprimer() -> None:
            self._service.supprimer(enseignant)
            afficher_bandeau(self._bandeau, f"« {enseignant.nom_complet} » supprimé.", succes=True)
            self._remplir()
            self._page.update()

        confirmer(self._page, "Supprimer l'enseignant", self._service.resume_suppression(enseignant), supprimer,
                  libelle_ok="Supprimer")


def creer_enseignants(page: ft.Page, naviguer) -> ft.Control:
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True,
                     controls=[EcranEnseignants(page, EnseignantService()).construire()])

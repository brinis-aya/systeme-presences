"""Emploi du temps : planification des séances, avec refus des conflits de salle et d'enseignant."""
from __future__ import annotations

import flet as ft

from app_responsable.services.seance_service import ErreurSeance, SeanceService
from app_responsable.views.outils import action, bloc_texte, champ, entier, ligne, liste_deroulante, ouvrir_formulaire
from commun.models.scolarite import Seance
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, confirmer, etat_vide, section
from commun.utils.theme import Couleurs, Espaces


class EcranEmplois:
    def __init__(self, page: ft.Page, service: SeanceService):
        self._page, self._service = page, service
        self._bandeau = bandeau_message()
        self._compteur = ft.Text(size=12, color=Couleurs.TEXTE_DOUX)
        self._liste = ft.Column(spacing=Espaces.S, controls=[])
        self._remplir()

    def construire(self) -> ft.Control:
        contenu = ft.Column(spacing=Espaces.M, controls=[
            ft.Row(alignment=ft.MainAxisAlignment.END, controls=[
                bouton_principal("Planifier une séance", lambda e: self._ouvrir_formulaire(None), icone=ft.Icons.ADD,
                                 pleine_largeur=False)]),
            self._bandeau, self._compteur, self._liste,
        ])
        return section("Emplois du temps", ft.Icons.CALENDAR_MONTH_OUTLINED, contenu)

    def _remplir(self) -> None:
        seances = self._service.lister()
        self._compteur.value = f"{len(seances)} séance(s) planifiée(s)"
        if seances:
            self._liste.controls = [self._ligne(s) for s in seances]
        else:
            self._liste.controls = [etat_vide(ft.Icons.CALENDAR_MONTH_OUTLINED, "Aucune séance planifiée.",
                                              "Utilisez le bouton « Planifier une séance ».")]

    def _ligne(self, s: Seance) -> ft.Control:
        return ligne(
            [bloc_texte(f"{s.jour} {s.heure_debut} – {s.heure_fin}",
                        f"{s.matiere} ({s.type_seance}) · {s.enseignant} · salle {s.salle} · {s.liste}")],
            [action(ft.Icons.EDIT_OUTLINED, "Modifier", lambda ev, x=s: self._ouvrir_formulaire(x)),
             action(ft.Icons.DELETE_OUTLINE, "Supprimer", lambda ev, x=s: self._demander_suppression(x),
                    Couleurs.DANGER)],
        )

    def _apres(self, texte: str) -> None:
        afficher_bandeau(self._bandeau, texte, succes=True)
        self._remplir()

    def _ouvrir_formulaire(self, seance: Seance | None) -> None:
        options = self._service.options()
        dd_jour = liste_deroulante("Jour", [(j, j) for j in self._service.jours()],
                                   seance.jour if seance else None)
        c_debut = champ("Heure de début", seance.heure_debut if seance else "", "HH:MM")
        c_fin = champ("Heure de fin", seance.heure_fin if seance else "", "HH:MM")
        dd_enseignant = liste_deroulante("Enseignant", options["enseignants"], seance.enseignant_id if seance else None)
        dd_matiere = liste_deroulante("Matière", options["matieres"], seance.matiere_id if seance else None)
        dd_salle = liste_deroulante("Salle", options["salles"], seance.salle_id if seance else None)
        dd_type = liste_deroulante("Type de séance", options["types"], seance.type_id if seance else None)
        dd_liste = liste_deroulante("Liste", options["listes"], seance.liste_id if seance else None)

        def valider() -> str:
            valeurs = dict(jour=dd_jour.value or "", heure_debut=c_debut.value or "", heure_fin=c_fin.value or "",
                           enseignant_id=entier(dd_enseignant.value), matiere_id=entier(dd_matiere.value),
                           salle_id=entier(dd_salle.value), type_id=entier(dd_type.value),
                           liste_id=entier(dd_liste.value))
            if seance is None:
                self._service.ajouter(**valeurs)
                return "Séance planifiée."
            self._service.modifier(seance.id, **valeurs)
            return "Modification enregistrée."

        ouvrir_formulaire(self._page, "Modifier la séance" if seance else "Planifier une séance",
                          [dd_jour, c_debut, c_fin, dd_enseignant, dd_matiere, dd_salle, dd_type, dd_liste], valider,
                          erreurs=ErreurSeance, apres=self._apres, hauteur=520)

    def _demander_suppression(self, seance: Seance) -> None:
        def supprimer() -> None:
            self._service.supprimer(seance)
            afficher_bandeau(self._bandeau, "Séance supprimée.", succes=True)
            self._remplir()
            self._page.update()

        confirmer(self._page, "Supprimer la séance",
                  f"Supprimer la séance du {seance.jour} {seance.heure_debut}–{seance.heure_fin} ({seance.matiere}) ?",
                  supprimer, libelle_ok="Supprimer")


def creer_emplois(page: ft.Page, naviguer) -> ft.Control:
    return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, controls=[EcranEmplois(page, SeanceService()).construire()])

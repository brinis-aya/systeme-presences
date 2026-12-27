"""Écrans pédagogiques : listes (et leurs membres) et matières."""
from __future__ import annotations

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.groupes_service import GroupesService
from app_responsable.services.matieres_service import MatieresService
from app_responsable.views.aide import paires
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.composants import bouton_secondaire
from commun.utils.ecran_liste import Action, Champ, Colonne, ConfigImport, ConfigListe, EcranListe, Filtre
from commun.utils.theme import Couleurs, Espaces


def ecran_matieres(page: ft.Page, ctx: ContexteResponsable, service: MatieresService | None = None) -> ft.Control:
    s, a = service or MatieresService(), ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Matières",
        colonnes=(Colonne("nom", "Matière"), Colonne("seances", "Séances")),
        charger=s.lister,
        champs=(Champ("nom", "Nom de la matière"),),
        creer=lambda v: s.creer(a, v),
        modifier=lambda ligne, v: s.modifier(a, ligne, v),
        supprimer=lambda ligne: s.supprimer(a, ligne),
        confirmation_suppression=lambda ligne: f"Supprimer la matière « {ligne['nom']} » ? Cette action est définitive.",
        importer=ConfigImport(s.analyser_import, lambda apercu: s.importer(a, apercu), "nom (ou matiere), une matière par ligne"),
        libelle_ajout="Ajouter une matière",
        vide="Aucune matière",
        titre_formulaire=lambda ligne: "Modifier la matière" if ligne else "Nouvelle matière",
    )).construire()


class EcranGroupes:
    """Liste des groupes ; l'action « Membres » remplace la vue par la liste des étudiants du groupe (retour possible)."""

    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: GroupesService, repo: PedagogieRepository):
        self._page, self._ctx, self._service, self._repo = page, ctx, service, repo
        self._conteneur = ft.Container(expand=True)
        self._conteneur.content = self._liste_groupes().construire()

    def construire(self) -> ft.Control:
        return self._conteneur

    def _liste_groupes(self) -> EcranListe:
        s, a, repo = self._service, self._ctx.compte, self._repo
        return EcranListe(self._page, self._ctx, ConfigListe(
            nom="Groupes",
            colonnes=(Colonne("nom", "Groupe"), Colonne("niveau", "Niveau"), Colonne("specialite", "Spécialité"),
                      Colonne("effectif", "Effectif"), Colonne("seances", "Séances")),
            charger=s.lister,
            champs=(Champ("nom", "Nom du groupe"),
                    Champ("niveau_id", "Niveau", "liste", lambda ligne: paires(repo.choix("niveau"))),
                    Champ("specialite_id", "Spécialité", "liste", lambda ligne: paires(repo.choix("specialite")))),
            creer=lambda v: s.creer(a, v),
            modifier=lambda ligne, v: s.modifier(a, ligne, v),
            supprimer=lambda ligne: s.supprimer(a, ligne),
            confirmation_suppression=lambda ligne: f"Supprimer le groupe « {ligne['nom']} » ? Cette action est définitive.",
            actions=(Action("Membres", ft.Icons.GROUPS_OUTLINED, lambda ligne: self._ouvrir_membres(ligne)),),
            filtres=(Filtre("niveau", "Niveau", lambda: paires(repo.choix("niveau"))),
                     Filtre("specialite", "Spécialité", lambda: paires(repo.choix("specialite")))),
            libelle_ajout="Ajouter un groupe",
            vide="Aucun groupe",
            titre_formulaire=lambda ligne: "Modifier le groupe" if ligne else "Nouveau groupe",
        ))

    def _config_membres(self, groupe: dict) -> ConfigListe:
        s, a, liste_id = self._service, self._ctx.compte, int(groupe["id"])
        return ConfigListe(
            nom=f"Membres {groupe['nom']}",
            colonnes=(Colonne("matricule", "Matricule"), Colonne("nom", "Nom"), Colonne("prenom", "Prénom")),
            charger=lambda filtres: s.membres(liste_id),
            champs=(Champ("etudiant", "Étudiant", "liste", lambda ligne: s.choix_hors_groupe(liste_id)),),
            creer=lambda v: s.ajouter_membre(a, liste_id, v["etudiant"]),
            supprimer=lambda ligne: s.retirer_membre(a, liste_id, ligne),
            confirmation_suppression=lambda ligne: f"Retirer {ligne['prenom']} {ligne['nom']} de ce groupe ?",
            importer=ConfigImport(lambda lignes: s.analyser_import(liste_id, lignes),
                                  lambda apercu: s.importer(a, liste_id, apercu), "matricule"),
            recherche="Rechercher un membre...",
            libelle_ajout="Ajouter un étudiant",
            vide="Aucun étudiant dans ce groupe",
            titre_formulaire=lambda ligne: "Ajouter un étudiant",
        )

    def _ouvrir_membres(self, groupe: dict) -> None:
        membres = EcranListe(self._page, self._ctx, self._config_membres(groupe)).construire()
        entete = ft.Row(spacing=Espaces.M, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            bouton_secondaire("Retour aux groupes", self._revenir, icone=ft.Icons.ARROW_BACK),
            ft.Text(f"Membres du groupe « {groupe['nom']} »", size=18, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)])
        self._conteneur.content = ft.Column(expand=True, spacing=Espaces.M, controls=[entete, membres])
        self._page.update()

    def _revenir(self, e=None) -> None:
        self._conteneur.content = self._liste_groupes().construire()
        self._page.update()


def ecran_groupes(page: ft.Page, ctx: ContexteResponsable, service: GroupesService | None = None,
                  repo: PedagogieRepository | None = None) -> ft.Control:
    return EcranGroupes(page, ctx, service or GroupesService(repo), repo or PedagogieRepository()).construire()

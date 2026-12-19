"""Écran Utilisateurs (UC20) : un onglet par type de compte (étudiants, enseignants, responsables)."""
from __future__ import annotations

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.services.utilisateur_service import UtilisateurService
from app_admin.views.ecran_liste import Action, Champ, Colonne, ConfigListe, EcranListe, Filtre, MessageDialogue
from commun.utils.theme import Couleurs, Espaces

CONFIRMATION_HISTORIQUE = " Son historique de présences sera conservé (le compte est archivé)."


def liste_etudiants(page, ctx: ContexteAdmin, s: UtilisateurService) -> EcranListe:
    a = ctx.compte
    aucun = [("", "— Aucun (affectation par le responsable) —")]
    return EcranListe(page, ctx, ConfigListe(
        nom="Étudiants",
        colonnes=(Colonne("matricule", "Matricule"), Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("niveau", "Niveau"),
                  Colonne("specialite", "Spécialité"), Colonne("groupes", "Groupes"), Colonne("badge", "Badge"), Colonne("compte", "Espace étudiant")),
        charger=lambda f: s.lister_etudiants(f["texte"], f["niveau"], f["specialite"], f["groupe"]),
        filtres=(Filtre("niveau", "Niveau", s.niveaux, largeur=130), Filtre("specialite", "Spécialité", s.specialites, largeur=170),
                 Filtre("groupe", "Groupe", s.groupes, largeur=220)),
        champs=(Champ("matricule", "Matricule"), Champ("nom", "Nom"), Champ("prenom", "Prénom"),
                Champ("niveau_id", "Niveau", "liste", lambda l: s.niveaux()),
                Champ("specialite_id", "Spécialité", "liste", lambda l: s.specialites()),
                Champ("groupe_id", "Groupe", "liste", lambda l: aucun + s.groupes(), facultatif=True)),
        creer=lambda v: MessageDialogue(s.enregistrer_etudiant(a, None, v)),
        modifier=lambda l, v: s.enregistrer_etudiant(a, l["id"], v),
        supprimer=lambda l: s.supprimer_etudiant(a, l["id"], f"{l['prenom']} {l['nom']}"),
        confirmation_suppression=lambda l: f"Supprimer l'étudiant {l['prenom']} {l['nom']} ({l['matricule']}) ?" + CONFIRMATION_HISTORIQUE,
        actions=(Action("Nouveau mot de passe", ft.Icons.KEY_OUTLINED,
                        lambda l: MessageDialogue(s.nouveau_mot_de_passe_etudiant(a, l["id"], l["matricule"])),
                        confirmation=lambda l: f"Générer un nouveau mot de passe provisoire pour {l['prenom']} {l['nom']} ?"),),
        recherche="Matricule, nom...", libelle_ajout="Ajouter un étudiant", vide="Aucun étudiant",
        titre_formulaire=lambda l: "Modifier l'étudiant" if l else "Ajouter un étudiant",
    ))


def liste_enseignants(page, ctx: ContexteAdmin, s: UtilisateurService) -> EcranListe:
    a = ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Enseignants",
        colonnes=(Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("email", "E-mail"), Colonne("username", "Identifiant"),
                  Colonne("seances", "Séances"), Colonne("badge", "Badge")),
        charger=lambda f: s.lister_enseignants(f["texte"]),
        champs=(Champ("nom", "Nom"), Champ("prenom", "Prénom"), Champ("email", "E-mail"), Champ("username", "Nom d'utilisateur")),
        creer=lambda v: MessageDialogue(s.enregistrer_enseignant(a, None, v)),
        modifier=lambda l, v: s.enregistrer_enseignant(a, l["id"], v),
        supprimer=lambda l: s.supprimer_enseignant(a, l["id"], f"{l['prenom']} {l['nom']}"),
        confirmation_suppression=lambda l: f"Supprimer l'enseignant {l['prenom']} {l['nom']} ?"
                                           + (" Il a des séances : le compte sera archivé et les séances conservées." if l["seances"] else ""),
        actions=(Action("Nouveau mot de passe", ft.Icons.KEY_OUTLINED,
                        lambda l: MessageDialogue(s.nouveau_mot_de_passe(a, "enseignant", l["id"], l["username"])),
                        confirmation=lambda l: f"Générer un nouveau mot de passe provisoire pour {l['username']} ?"),),
        libelle_ajout="Ajouter un enseignant", vide="Aucun enseignant",
        titre_formulaire=lambda l: "Modifier l'enseignant" if l else "Ajouter un enseignant",
    ))


def liste_responsables(page, ctx: ContexteAdmin, s: UtilisateurService) -> EcranListe:
    a = ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Responsables du département",
        colonnes=(Colonne("username", "Identifiant"), Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("email", "E-mail")),
        charger=lambda f: s.lister_responsables(f["texte"]),
        champs=(Champ("username", "Nom d'utilisateur"), Champ("nom", "Nom", facultatif=True), Champ("prenom", "Prénom", facultatif=True),
                Champ("email", "E-mail", facultatif=True)),
        creer=lambda v: MessageDialogue(s.enregistrer_responsable(a, None, v)),
        modifier=lambda l, v: s.enregistrer_responsable(a, l["id"], v),
        supprimer=lambda l: s.supprimer_responsable(a, l["id"], l["username"]),
        confirmation_suppression=lambda l: f"Supprimer le compte responsable {l['username']} ?",
        actions=(Action("Nouveau mot de passe", ft.Icons.KEY_OUTLINED,
                        lambda l: MessageDialogue(s.nouveau_mot_de_passe(a, "responsable", l["id"], l["username"])),
                        confirmation=lambda l: f"Générer un nouveau mot de passe provisoire pour {l['username']} ?"),),
        exporter=False, libelle_ajout="Ajouter un responsable", vide="Aucun responsable",
        titre_formulaire=lambda l: "Modifier le responsable" if l else "Ajouter un responsable",
    ))


ONGLETS = (("etudiants", "Étudiants", ft.Icons.SCHOOL_OUTLINED, liste_etudiants),
           ("enseignants", "Enseignants", ft.Icons.BADGE_OUTLINED, liste_enseignants),
           ("responsables", "Responsables", ft.Icons.MANAGE_ACCOUNTS_OUTLINED, liste_responsables))


class EcranUtilisateurs:
    def __init__(self, page: ft.Page, ctx: ContexteAdmin, service: UtilisateurService | None = None):
        self._page, self._ctx, self._service = page, ctx, service or UtilisateurService()
        self.onglets = ft.Row(spacing=Espaces.S)
        self.zone = ft.Container(expand=True)
        self.ecran: EcranListe | None = None
        self.choisir("etudiants", mettre_a_jour=False)

    def choisir(self, cle: str, mettre_a_jour: bool = True) -> None:
        self._ctx.toucher()
        fabrique = next(o[3] for o in ONGLETS if o[0] == cle)
        self.ecran = fabrique(self._page, self._ctx, self._service)
        self.zone.content = self.ecran.construire()
        self.onglets.controls = [
            ft.Button(content=ft.Text(libelle), icon=icone, on_click=lambda e, c=c: self.choisir(c), height=38,
                      style=ft.ButtonStyle(color=Couleurs.BLANC if c == cle else Couleurs.PRIMAIRE, icon_color=Couleurs.BLANC if c == cle else Couleurs.PRIMAIRE,
                                           bgcolor=Couleurs.PRIMAIRE if c == cle else Couleurs.PRIMAIRE_PALE, elevation=0))
            for c, libelle, icone, _ in ONGLETS]
        if mettre_a_jour:
            self._page.update()

    def construire(self) -> ft.Control:
        return ft.Column(expand=True, spacing=Espaces.M, controls=[self.onglets, self.zone])


def ecran_utilisateurs(page, ctx) -> ft.Control:
    return EcranUtilisateurs(page, ctx).construire()

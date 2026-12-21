"""Écran Utilisateurs (UC20) : un onglet par type de compte (étudiants, enseignants, responsables)."""
from __future__ import annotations

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.services.utilisateur_service import UtilisateurService
from app_admin.views.ecran_liste import Action, Champ, Colonne, ConfigListe, EcranListe, EcranOnglets, Filtre, MessageDialogue

CONFIRMATION_HISTORIQUE = " Il ne pourra plus se connecter et son badge sera désactivé ; son historique est conservé."


def liste_etudiants(page, ctx: ContexteAdmin, s: UtilisateurService) -> EcranListe:
    a = ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Étudiants",
        colonnes=(Colonne("matricule", "Matricule"), Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("email", "E-mail"), Colonne("niveau", "Niveau"),
                  Colonne("specialite", "Spécialité"), Colonne("groupes", "Groupes"), Colonne("badge", "Badge"), Colonne("compte", "Espace étudiant")),
        charger=lambda f: s.lister_etudiants(f["texte"], f["niveau"], f["specialite"], f["groupe"]),
        filtres=(Filtre("niveau", "Niveau", s.niveaux, largeur=130), Filtre("specialite", "Spécialité", s.specialites, largeur=170),
                 Filtre("groupe", "Groupe", s.groupes, largeur=220)),
        champs=(Champ("matricule", "Matricule"), Champ("nom", "Nom"), Champ("prenom", "Prénom"), Champ("email", "E-mail"),
                Champ("groupe_id", "Groupe", "liste", lambda l: s.groupes(), aide="Le groupe fixe le niveau et la spécialité")),
        creer=lambda v: MessageDialogue(s.enregistrer_etudiant(a, None, v)),
        modifier=lambda l, v: s.enregistrer_etudiant(a, l["id"], v),
        supprimer=lambda l: s.supprimer(a, "étudiant", l["id"], f"{l['prenom']} {l['nom']}"),
        confirmation_suppression=lambda l: f"Supprimer l'étudiant {l['prenom']} {l['nom']} ({l['matricule']}) ?" + CONFIRMATION_HISTORIQUE,
        actions=(Action("Nouveau mot de passe", ft.Icons.KEY_OUTLINED,
                        lambda l: MessageDialogue(s.nouveau_mot_de_passe(a, "étudiant", l["id"], l["matricule"])),
                        confirmation=lambda l: f"Générer un nouveau mot de passe provisoire pour {l['prenom']} {l['nom']} ?"),),
        recherche="Matricule, nom...", libelle_ajout="Ajouter un étudiant", vide="Aucun étudiant",
        titre_formulaire=lambda l: "Modifier l'étudiant" if l else "Ajouter un étudiant",
    ))


def liste_enseignants(page, ctx: ContexteAdmin, s: UtilisateurService) -> EcranListe:
    a = ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Enseignants",
        colonnes=(Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("email", "E-mail"), Colonne("username", "Identifiant"),
                  Colonne("grade", "Grade"), Colonne("seances", "Séances"), Colonne("badge", "Badge")),
        charger=lambda f: s.lister_enseignants(f["texte"]),
        champs=(Champ("nom", "Nom"), Champ("prenom", "Prénom"), Champ("email", "E-mail"), Champ("username", "Nom d'utilisateur"),
                Champ("grade", "Grade", facultatif=True)),
        creer=lambda v: MessageDialogue(s.enregistrer_enseignant(a, None, v)),
        modifier=lambda l, v: s.enregistrer_enseignant(a, l["id"], v),
        supprimer=lambda l: s.supprimer(a, "enseignant", l["id"], f"{l['prenom']} {l['nom']}"),
        confirmation_suppression=lambda l: f"Supprimer l'enseignant {l['prenom']} {l['nom']} ?" + CONFIRMATION_HISTORIQUE
                                           + (f" Ses {l['seances_planifiees']} séance(s) à venir devront être réattribuées par le responsable."
                                              if l["seances_planifiees"] else ""),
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
        champs=(Champ("username", "Nom d'utilisateur"), Champ("nom", "Nom"), Champ("prenom", "Prénom"), Champ("email", "E-mail")),
        creer=lambda v: MessageDialogue(s.enregistrer_responsable(a, None, v)),
        modifier=lambda l, v: s.enregistrer_responsable(a, l["id"], v),
        supprimer=lambda l: s.supprimer(a, "responsable", l["id"], l["username"]),
        confirmation_suppression=lambda l: f"Supprimer le compte responsable {l['username']} ?" + CONFIRMATION_HISTORIQUE,
        actions=(Action("Nouveau mot de passe", ft.Icons.KEY_OUTLINED,
                        lambda l: MessageDialogue(s.nouveau_mot_de_passe(a, "responsable", l["id"], l["username"])),
                        confirmation=lambda l: f"Générer un nouveau mot de passe provisoire pour {l['username']} ?"),),
        exporter=False, libelle_ajout="Ajouter un responsable", vide="Aucun responsable",
        titre_formulaire=lambda l: "Modifier le responsable" if l else "Ajouter un responsable",
    ))


def EcranUtilisateurs(page: ft.Page, ctx: ContexteAdmin, service: UtilisateurService | None = None) -> EcranOnglets:
    s = service or UtilisateurService()
    return EcranOnglets(page, ctx, (
        ("etudiants", "Étudiants", ft.Icons.SCHOOL_OUTLINED, lambda: liste_etudiants(page, ctx, s)),
        ("enseignants", "Enseignants", ft.Icons.BADGE_OUTLINED, lambda: liste_enseignants(page, ctx, s)),
        ("responsables", "Responsables", ft.Icons.MANAGE_ACCOUNTS_OUTLINED, lambda: liste_responsables(page, ctx, s)),
    ))


def ecran_utilisateurs(page, ctx) -> ft.Control:
    return EcranUtilisateurs(page, ctx).construire()

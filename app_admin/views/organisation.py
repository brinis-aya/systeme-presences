"""Écrans Niveaux (UC26), Spécialités (UC27), Salles (UC24) et Points de contrôle (UC25)."""
from __future__ import annotations

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.services.referentiel_service import ReferentielService
from app_admin.services.salle_service import SalleService
from app_admin.views.ecran_liste import Action, Champ, Colonne, ConfigImport, ConfigListe, EcranListe, MessageDialogue
from commun.models.libelles import TYPES_SALLE


def _referentiel(page: ft.Page, ctx: ContexteAdmin, table: str, nom: str, avec_import: bool, service=None) -> EcranListe:
    s = service or ReferentielService(table)
    a = ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom=nom,
        colonnes=(Colonne("nom", "Nom"), Colonne("groupes", "Groupes"), Colonne("etudiants", "Étudiants")),
        charger=lambda f: s.lister(f["texte"]),
        champs=(Champ("nom", "Nom"),),
        creer=lambda v: s.creer(a, v["nom"]),
        modifier=lambda l, v: s.modifier(a, l["id"], v["nom"]),
        supprimer=lambda l: s.supprimer(a, l["id"], l["nom"]),
        confirmation_suppression=lambda l: f"Supprimer « {l['nom']} » ? Cette action est définitive.",
        importer=ConfigImport(s.analyser, lambda ap: s.importer(a, ap), "nom") if avec_import else None,
        libelle_ajout=f"Ajouter {'un niveau' if table == 'niveau' else 'une spécialité'}",
        vide=f"Aucun{'' if table == 'niveau' else 'e'} {s.objet}",
        titre_formulaire=lambda l: ("Modifier " if l else "Ajouter ") + ("le niveau" if table == "niveau" else "la spécialité"),
    ))


def ecran_niveaux(page, ctx, service=None) -> ft.Control:
    return _referentiel(page, ctx, "niveau", "Niveaux", True, service).construire()


def ecran_specialites(page, ctx, service=None) -> ft.Control:
    return _referentiel(page, ctx, "specialite", "Spécialités", False, service).construire()


def liste_salles(page, ctx, service: SalleService | None = None) -> EcranListe:
    s = service or SalleService()
    a = ctx.compte

    return EcranListe(page, ctx, ConfigListe(
        nom="Salles",
        colonnes=(Colonne("nom", "Nom"), Colonne("type_libelle", "Type"), Colonne("points", "Points de contrôle"), Colonne("seances", "Séances")),
        charger=lambda f: s.lister_salles(f["texte"]),
        champs=(Champ("nom", "Nom"), Champ("type", "Type", "liste", lambda l: list(TYPES_SALLE.items())),
                Champ("points_ids", "Points de contrôle", "cases", lambda l: s.points_disponibles(l["id"] if l else None),
                      aide="Seuls les points libres (ou déjà dans cette salle) sont proposés.")),
        creer=lambda v: s.enregistrer_salle(a, None, v["nom"], v["type"], v["points_ids"]),
        modifier=lambda l, v: s.enregistrer_salle(a, l["id"], v["nom"], v["type"], v["points_ids"]),
        supprimer=lambda l: s.supprimer_salle(a, l["id"], l["nom"]),
        confirmation_suppression=lambda l: f"Supprimer la salle « {l['nom']} » ? Ses points de contrôle seront libérés.",
        libelle_ajout="Ajouter une salle", vide="Aucune salle",
        titre_formulaire=lambda l: "Modifier la salle" if l else "Ajouter une salle",
    ))


def ecran_salles(page, ctx) -> ft.Control:
    return liste_salles(page, ctx).construire()


def liste_points(page, ctx, service: SalleService | None = None) -> EcranListe:
    s = service or SalleService()
    a = ctx.compte

    def creer(v):
        message, cle = s.creer_point(a, v["identifiant"], v["description"])
        return MessageDialogue(f"{message}\n\nClé de l'équipement (à copier maintenant dans le boîtier, elle ne sera plus affichée) :\n{cle}")

    def nouvelle_cle(l):
        return MessageDialogue(f"Nouvelle clé du point « {l['identifiant']} » (l'ancienne ne fonctionne plus) :\n{s.nouvelle_cle(a, l['id'])}")

    return EcranListe(page, ctx, ConfigListe(
        nom="Points de contrôle",
        colonnes=(Colonne("identifiant", "Identifiant"), Colonne("description", "Localisation"), Colonne("salle", "Salle"), Colonne("etat", "État")),
        charger=lambda f: s.lister_points(f["texte"]),
        champs=(Champ("identifiant", "Identifiant", aide="ex. PC-A101-1"), Champ("description", "Localisation", facultatif=True)),
        creer=creer,
        modifier=lambda l, v: s.modifier_point(a, l["id"], v["identifiant"], v["description"]),
        supprimer=lambda l: s.supprimer_point(a, l["id"], l["identifiant"]),
        confirmation_suppression=lambda l: f"Supprimer le point de contrôle « {l['identifiant']} » ?",
        actions=(
            Action("Désactiver", ft.Icons.TOGGLE_ON, lambda l: s.changer_etat_point(a, l["id"], False), visible=lambda l: bool(l["actif"]),
                   confirmation=lambda l: f"Désactiver « {l['identifiant']} » ? Il refusera tous les accès jusqu'à sa réactivation."),
            Action("Activer", ft.Icons.TOGGLE_OFF_OUTLINED, lambda l: s.changer_etat_point(a, l["id"], True), visible=lambda l: not l["actif"]),
            Action("Nouvelle clé", ft.Icons.KEY_OUTLINED, nouvelle_cle,
                   confirmation=lambda l: f"Générer une nouvelle clé pour « {l['identifiant']} » ? Le boîtier devra être reconfiguré."),
        ),
        libelle_ajout="Ajouter un point", vide="Aucun point de contrôle",
        titre_formulaire=lambda l: "Modifier le point de contrôle" if l else "Ajouter un point de contrôle",
    ))


def ecran_points(page, ctx) -> ft.Control:
    return liste_points(page, ctx).construire()

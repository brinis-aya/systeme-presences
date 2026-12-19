"""Écrans Agents de service (UC21) et Badges (UC22, UC23)."""
from __future__ import annotations

import flet as ft

from app_admin.contexte import ContexteAdmin
from app_admin.services.agent_service import TYPES, AgentService
from app_admin.views.ecran_liste import Action, Champ, Colonne, ConfigImport, ConfigListe, EcranListe, Filtre


def liste_agents(page, ctx: ContexteAdmin, service: AgentService | None = None) -> EcranListe:
    s, a = service or AgentService(), ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Agents de service",
        colonnes=(Colonne("nom", "Nom"), Colonne("prenom", "Prénom"), Colonne("telephone", "Téléphone"), Colonne("fonction", "Fonction"),
                  Colonne("badge", "Badge")),
        charger=lambda f: s.lister_agents(f["texte"]),
        champs=(Champ("nom", "Nom"), Champ("prenom", "Prénom"), Champ("telephone", "Téléphone", facultatif=True),
                Champ("fonction", "Fonction", aide="ménage, maintenance...", facultatif=True)),
        creer=lambda v: s.enregistrer_agent(a, None, v),
        modifier=lambda l, v: s.enregistrer_agent(a, l["id"], v),
        supprimer=lambda l: s.supprimer_agent(a, l["id"], f"{l['prenom']} {l['nom']}"),
        confirmation_suppression=lambda l: f"Supprimer l'agent {l['prenom']} {l['nom']} ? Son badge sera supprimé ; ses passages restent dans le journal.",
        importer=ConfigImport(s.analyser_import, lambda ap: s.importer(a, ap), "nom, prenom, telephone, fonction, uid (facultatif)"),
        libelle_ajout="Ajouter un agent", vide="Aucun agent de service",
        titre_formulaire=lambda l: "Modifier l'agent" if l else "Ajouter un agent",
    ))


def liste_badges(page, ctx: ContexteAdmin, service: AgentService | None = None) -> EcranListe:
    s, a = service or AgentService(), ctx.compte
    return EcranListe(page, ctx, ConfigListe(
        nom="Badges",
        colonnes=(Colonne("personne", "Personne"), Colonne("type_libelle", "Type"), Colonne("reference", "Matricule / identifiant"),
                  Colonne("badge", "Badge actif"), Colonne("associe_le", "Associé le"), Colonne("anciens", "Anciens badges")),
        charger=lambda f: s.personnes(f["texte"], f["type"], f["etat"]),
        filtres=(Filtre("type", "Type", lambda: list(TYPES.items()), largeur=180),
                 Filtre("etat", "Badge", lambda: [("avec", "Avec badge actif"), ("sans", "Sans badge actif")], largeur=190)),
        champs=(Champ("uid", "UID du badge", aide="Saisissez l'UID ou présentez le badge au lecteur USB"),),
        modifier=lambda l, v: s.associer(a, l["type"], l["id"], l["personne"], v["uid"]),
        actions=(Action("Désactiver (badge perdu)", ft.Icons.CREDIT_CARD_OFF_OUTLINED,
                        lambda l: s.declarer_perdu(a, l["type"], l["id"], l["personne"]), visible=lambda l: l["actif"],
                        confirmation=lambda l: f"Désactiver le badge {l['badge']} de {l['personne']} ? Il sera refusé immédiatement "
                                               "par tous les points de contrôle et ne pourra plus être réattribué."),),
        recherche="Nom, matricule, UID...", vide="Aucune personne",
        libelle_modifier="Associer un badge", icone_modifier=ft.Icons.CONTACTLESS_OUTLINED,
        titre_formulaire=lambda l: f"Associer un badge — {l['personne']}" + (" (remplace le badge actif)" if l and l["actif"] else ""),
    ))


def ecran_agents(page, ctx) -> ft.Control:
    return liste_agents(page, ctx).construire()


def ecran_badges(page, ctx) -> ft.Control:
    return liste_badges(page, ctx).construire()

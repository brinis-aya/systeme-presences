"""Rapports, et consultation des niveaux et spécialités."""
from __future__ import annotations

import flet as ft

from app_admin.services.referentiel_service import ReferentielService
from app_responsable.contexte import ContexteResponsable
from app_responsable.services.rapports_service import RapportsService
from app_responsable.services.seances_service import SeancesService
from commun.utils.ecran_liste import Colonne, ConfigListe, EcranListe, EcranOnglets, Filtre


def ecran_rapports(page: ft.Page, ctx: ContexteResponsable) -> ft.Control:
    s, choix = RapportsService(), SeancesService().choix
    periode = (Filtre("du", "Du", aide="JJ/MM/AAAA", largeur=140), Filtre("au", "Au", aide="JJ/MM/AAAA", largeur=140))
    criteres = (Filtre("matiere", "Matière", lambda: choix("matiere")), Filtre("groupe", "Groupe", lambda: choix("groupe")),
                Filtre("salle", "Salle", lambda: choix("salle")), *periode)

    def liste(nom, colonnes, charger, filtres=criteres, recherche="Étudiant (nom ou matricule)"):
        return EcranListe(page, ctx, ConfigListe(nom=nom, colonnes=colonnes, charger=charger, filtres=filtres,
                                                 recherche=recherche, vide="Aucune donnée disponible"))

    def taux(par, titre):
        return liste(f"Taux de présence par {titre.lower()}",
                     (Colonne("nom", titre), Colonne("presences", "Présences"), Colonne("absences", "Absences"),
                      Colonne("taux", "Taux de présence")),
                     lambda f: s.taux(par, f))

    feuilles = (Colonne("date_fr", "Date"), Colonne("heure", "Heure"), Colonne("matiere", "Matière"),
                Colonne("groupe", "Groupe"), Colonne("salle", "Salle"), Colonne("matricule", "Matricule"),
                Colonne("etudiant", "Étudiant"), Colonne("statut_libelle", "Statut"))
    occupation = (Colonne("nom", "Salle"), Colonne("periode", "Période"), Colonne("heures", "Heures de séances"),
                  Colonne("ouverture", "Heures d'ouverture"), Colonne("taux", "Taux d'occupation"))

    return EcranOnglets(page, ctx, (
        ("feuilles", "Feuilles de présence", ft.Icons.FACT_CHECK_OUTLINED,
         lambda: liste("Feuilles de présence", feuilles, s.feuilles)),
        ("etudiant", "Par étudiant", ft.Icons.PERSON_OUTLINE, lambda: taux("etudiant", "Étudiant")),
        ("matiere", "Par matière", ft.Icons.MENU_BOOK_OUTLINED, lambda: taux("matiere", "Matière")),
        ("groupe", "Par groupe", ft.Icons.GROUPS_OUTLINED, lambda: taux("groupe", "Groupe")),
        ("salles", "Occupation des salles", ft.Icons.MEETING_ROOM_OUTLINED,
         lambda: liste("Occupation des salles", occupation, s.occupation,
                       (*periode, Filtre("ouverture", "Ouverture (h/jour)", aide="8", largeur=160)), recherche=None)),
    )).construire()


def ecran_niveaux_specialites(page: ft.Page, ctx: ContexteResponsable) -> ft.Control:
    """Consultation seule : la gestion revient à l'administrateur (EF-27)."""
    def liste(table, titre):
        service = ReferentielService(table)
        return EcranListe(page, ctx, ConfigListe(
            nom=titre, colonnes=(Colonne("nom", "Nom"), Colonne("groupes", "Groupes"), Colonne("etudiants", "Étudiants")),
            charger=lambda f: service.lister(f["texte"]), vide="Aucun résultat"))

    return EcranOnglets(page, ctx, (
        ("niveau", "Niveaux", ft.Icons.LAYERS_OUTLINED, lambda: liste("niveau", "Niveaux")),
        ("specialite", "Spécialités", ft.Icons.ACCOUNT_TREE_OUTLINED, lambda: liste("specialite", "Spécialités")),
    )).construire()

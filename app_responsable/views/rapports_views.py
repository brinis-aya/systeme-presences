"""Rapports, et consultation des niveaux et spécialités."""
from __future__ import annotations

import flet as ft

from app_admin.services.referentiel_service import ReferentielService
from app_responsable.contexte import ContexteResponsable
from app_responsable.services.rapports_service import RapportsService
from app_responsable.views.aide import paires, tableau
from commun.repositories.consultation_repository import ConsultationRepository
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.composants import carte
from commun.utils.ecran_liste import Colonne, ConfigListe, EcranListe, EcranOnglets, ErreurMetier, Filtre
from commun.utils.theme import Couleurs


class _EcranRapport(EcranListe):
    """Liste précédée des indicateurs et des 7 derniers jours, recalculés avec les filtres."""

    def __init__(self, page: ft.Page, ctx: ContexteResponsable, config: ConfigListe, service: RapportsService):
        self._rapports = service
        self.entete = ft.Column(spacing=8)
        self.tendance = ft.Container()
        super().__init__(page, ctx, config)

    def actualiser(self, mettre_a_jour: bool = True) -> None:
        try:
            s = self._rapports.synthese(self.valeurs_filtres())
        except ErreurMetier:
            self.entete.controls = []
            self.tendance.content = None
        else:
            cartes = ((ft.Icons.CALENDAR_MONTH_OUTLINED, "Séances", "seances", "dans le périmètre"),
                      (ft.Icons.PEOPLE_OUTLINE, "Étudiants", "etudiants", "concernés"),
                      (ft.Icons.CHECK_CIRCLE_OUTLINE, "Présents", "presents", "retards compris"),
                      (ft.Icons.SCHEDULE, "En retard", "retards", "pointages"),
                      (ft.Icons.CANCEL_OUTLINED, "Absents", "absents", "pointages"),
                      (ft.Icons.TRENDING_UP, "Taux de présence", "taux", "présents / total"))
            jours = s["jours"]
            self.entete.controls = [
                ft.Row(wrap=True, spacing=8, run_spacing=8, controls=[
                    ft.Container(width=145, padding=10, bgcolor=Couleurs.CARTE, border_radius=10,
                                 border=ft.Border.all(1, Couleurs.BORDURE), tooltip=note, content=ft.Column(spacing=0, controls=[
                                     ft.Text(titre, size=11.5, color=Couleurs.TEXTE_DOUX, no_wrap=True),
                                     ft.Text(str(s[cle]), size=20, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)]))
                    for _, titre, cle, note in cartes])]
            self.tendance.content = carte(ft.Column(spacing=4, controls=[
                    ft.Text("Présences des 7 derniers jours", weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                    tableau(("Jour", *[j[0] for j in jours]),
                            [("Présents", *[j[1] for j in jours]), ("En retard", *[j[2] for j in jours]),
                             ("Absents", *[j[3] for j in jours])])]))
        super().actualiser(mettre_a_jour)

    def construire(self) -> ft.Control:
        return ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=12,
                         controls=[self.entete, ft.Container(height=520, content=super().construire()), self.tendance])


def ecran_rapports(page: ft.Page, ctx: ContexteResponsable) -> ft.Control:
    s, repo = RapportsService(), PedagogieRepository()
    etudiants = ConsultationRepository()

    def choix(quoi):
        return paires(repo.choix(quoi))
    periode = (Filtre("du", "Du", aide="JJ/MM/AAAA", largeur=140), Filtre("au", "Au", aide="JJ/MM/AAAA", largeur=140))
    criteres = (Filtre("niveau", "Niveau", lambda: choix("niveau")),
                Filtre("enseignant", "Enseignant", lambda: choix("enseignant")),
                Filtre("etudiant", "Étudiant", lambda: [(str(e["id"]), f"{e['matricule']} {e['prenom']} {e['nom']}")
                                                       for e in etudiants.etudiants("")], largeur=240),
                Filtre("matiere", "Matière", lambda: choix("matiere")), Filtre("groupe", "Groupe", lambda: choix("groupe")),
                Filtre("salle", "Salle", lambda: choix("salle")), *periode)

    def liste(nom, colonnes, charger, filtres=criteres, recherche="Nom ou matricule", indicateurs=True):
        config = ConfigListe(nom=nom, colonnes=colonnes, charger=charger, filtres=filtres,
                             recherche=recherche, vide="Aucune donnée disponible")
        return _EcranRapport(page, ctx, config, s) if indicateurs else EcranListe(page, ctx, config)

    def taux(par, titre):
        return liste(f"Taux de présence par {titre.lower()}",
                     (Colonne("nom", titre), Colonne("presences", "Présences"), Colonne("retards", "Dont retards"), Colonne("absences", "Absences"),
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
                       (*periode, Filtre("ouverture", "Ouverture (h/jour)", aide="6", largeur=160)), recherche=None, indicateurs=False)),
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

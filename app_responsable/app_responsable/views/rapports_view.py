"""Écran Rapports : choix du type, du cycle (niveau), de la liste, de la matière et de la période ; statistiques ; exports.

Les exports demandent à l'utilisateur l'emplacement d'enregistrement (boîte « Enregistrer sous »).
"""
from __future__ import annotations

import logging

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.rapport_service import TYPES_RAPPORT, FiltresRapport, RapportService, ResultatRapport
from app_responsable.views.aide import paires, tableau
from commun.metier import ErreurMetier
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.repositories.consultation_repository import ConsultationRepository
from commun.utils.composants import afficher_bandeau, bandeau_message, bouton_principal, bouton_secondaire, carte, carte_statistique
from commun.utils.import_fichier import normaliser
from commun.utils.texte import entier
from commun.utils.theme import Couleurs, Espaces, Rayons

journal = logging.getLogger(__name__)
LIGNES_TABLEAU = 200


def _liste(libelle: str, lignes, largeur: int = 210) -> ft.Dropdown:
    return ft.Dropdown(label=libelle, width=largeur, dense=True, value="", editable=False, enable_filter=True,
                       options=[ft.DropdownOption(key="", text="Tous")] + [ft.DropdownOption(key=k, text=t) for k, t in lignes])


class EcranRapports:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: RapportService, repo: PedagogieRepository,
                 consultation: ConsultationRepository):
        self._page, self._ctx, self._service = page, ctx, service
        self._resultat: ResultatRapport | None = None
        self._bandeau = bandeau_message()
        self._type = ft.Dropdown(label="Type de rapport", width=330, dense=True, value="general",
                                 options=[ft.DropdownOption(key=k, text=v) for k, v in TYPES_RAPPORT.items()])
        self._niveau = _liste("Cycle (niveau)", paires(repo.choix("niveau")), 170)
        self._groupe = _liste("Liste", paires(repo.choix("groupe")), 200)
        self._matiere = _liste("Matière", paires(repo.choix("matiere")), 210)
        self._enseignant = _liste("Enseignant", paires(repo.choix("enseignant")), 220)
        self._salle = _liste("Salle", paires(repo.choix("salle")), 160)
        self._etudiant = _liste("Étudiant", [(str(e["id"]), f"{e['matricule']} {e['prenom']} {e['nom']}")
                                             for e in consultation.etudiants("")], 260)
        self._du = ft.TextField(label="Du (AAAA-MM-JJ)", width=170, dense=True, border_radius=Rayons.PETIT + 2)
        self._au = ft.TextField(label="Au (AAAA-MM-JJ)", width=170, dense=True, border_radius=Rayons.PETIT + 2)
        self._zone = ft.Column(expand=True, spacing=Espaces.M)
        self._conteneur = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=Espaces.M, controls=[
            carte(ft.Column(spacing=Espaces.M, controls=[
                ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.M, controls=[
                    self._type, self._niveau, self._groupe, self._matiere, self._enseignant, self._salle, self._etudiant,
                    self._du, self._au]),
                ft.Row(spacing=Espaces.M, controls=[
                    bouton_principal("Générer le rapport", self._generer, icone=ft.Icons.INSERT_CHART_OUTLINED, pleine_largeur=False),
                    bouton_secondaire("Exporter Excel", lambda e: self._page.run_task(self._exporter, "excel"), icone=ft.Icons.TABLE_CHART_OUTLINED),
                    bouton_secondaire("Exporter PDF", lambda e: self._page.run_task(self._exporter, "pdf"), icone=ft.Icons.PICTURE_AS_PDF_OUTLINED),
                ]),
            ])),
            self._bandeau,
            self._zone,
        ])
        self._generer()

    def construire(self) -> ft.Control:
        return self._conteneur

    def _filtres(self) -> FiltresRapport:
        return FiltresRapport(
            type=self._type.value or "general", du=(self._du.value or "").strip(), au=(self._au.value or "").strip(),
            niveau_id=entier(self._niveau.value), groupe_id=entier(self._groupe.value), matiere_id=entier(self._matiere.value),
            enseignant_id=entier(self._enseignant.value), salle_id=entier(self._salle.value), etudiant_id=entier(self._etudiant.value))

    def _generer(self, e=None) -> None:
        try:
            self._resultat = self._service.generer(self._filtres())
        except ErreurMetier as erreur:
            self._resultat = None
            afficher_bandeau(self._bandeau, str(erreur), succes=False)
        except Exception:
            journal.exception("Génération du rapport")
            self._resultat = None
            afficher_bandeau(self._bandeau, "Le rapport n'a pas pu être généré. Réessayez.", succes=False)
        else:
            afficher_bandeau(self._bandeau, f"{self._resultat.titre} — {self._resultat.periode}", succes=True)
        self._zone.controls = [self._rendu()] if self._resultat else []
        self._page.update()

    def _rendu(self) -> ft.Control:
        r = self._resultat
        s = r.synthese
        taux = "—" if s["taux_presence"] is None else f"{s['taux_presence']} %"
        cartes = ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.M, controls=[
            carte_statistique(ft.Icons.CALENDAR_MONTH_OUTLINED, "Séances", str(s["seances"]), "dans le périmètre", Couleurs.PRIMAIRE),
            carte_statistique(ft.Icons.PEOPLE_OUTLINE, "Étudiants", str(s["etudiants"]), "avec au moins une présence", Couleurs.PRIMAIRE),
            carte_statistique(ft.Icons.CHECK_CIRCLE_OUTLINE, "Présents", str(s["presents"]), "pointages", Couleurs.PRIMAIRE),
            carte_statistique(ft.Icons.CANCEL_OUTLINED, "Absents", str(s["absents"]), "pointages", Couleurs.PRIMAIRE),
            carte_statistique(ft.Icons.TRENDING_UP, "Taux de présence", taux, "présents / (présents + absents)", Couleurs.PRIMAIRE),
        ])
        tendance = tableau(("Jour", "Présents", "Absents"), [(j, p, a) for j, p, a in r.tendance])
        lignes = r.lignes[:LIGNES_TABLEAU]
        note = (f"Les {LIGNES_TABLEAU} premières lignes sont affichées ; l'export contient les {len(r.lignes)} lignes."
                if len(r.lignes) > LIGNES_TABLEAU else f"{len(r.lignes)} ligne(s).")
        return ft.Column(spacing=Espaces.M, controls=[
            cartes,
            carte(ft.Column(spacing=Espaces.S, controls=[
                ft.Text("Présences des 7 derniers jours", weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                tendance])),
            carte(ft.Column(spacing=Espaces.S, controls=[
                ft.Text(r.titre, size=17, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                ft.Text(note, size=12, color=Couleurs.TEXTE_DOUX),
                tableau(r.colonnes, lignes) if lignes else ft.Text("Aucune donnée pour ces filtres.", color=Couleurs.TEXTE_DOUX),
            ])),
        ])

    async def _exporter(self, format_: str) -> None:
        if self._resultat is None or not self._resultat.lignes:
            afficher_bandeau(self._bandeau, "Aucune donnée à exporter pour ces filtres.", succes=False)
            self._page.update()
            return
        try:
            contenu = self._resultat.excel() if format_ == "excel" else self._resultat.pdf()
            nom = f"{normaliser(self._resultat.titre)}.{'xlsx' if format_ == 'excel' else 'pdf'}"
            await ft.FilePicker().save_file(file_name=nom, src_bytes=contenu)
        except Exception:
            journal.exception("Export du rapport")
            afficher_bandeau(self._bandeau, "L'export a échoué. Réessayez.", succes=False)
        else:
            afficher_bandeau(self._bandeau, "Fichier généré : choisissez l'emplacement d'enregistrement.", succes=True)
        self._page.update()


def ecran_rapports(page: ft.Page, ctx: ContexteResponsable, service: RapportService | None = None,
                   repo: PedagogieRepository | None = None, consultation: ConsultationRepository | None = None) -> ft.Control:
    repo = repo or PedagogieRepository()
    consultation = consultation or ConsultationRepository()
    return EcranRapports(page, ctx, service or RapportService(), repo, consultation).construire()

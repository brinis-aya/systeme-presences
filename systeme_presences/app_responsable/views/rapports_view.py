"""Rapports de présence : consultation par matière et par liste, détail par rapport, statistiques par étudiant."""
from __future__ import annotations

import flet as ft

from app_responsable.services.rapport_service import RapportService
from app_responsable.views.outils import action, bloc_texte, entier, ligne, liste_deroulante, texte
from commun.models.scolarite import RapportResume
from commun.utils.composants import bandeau_message, etat_vide, section
from commun.utils.theme import Couleurs, Espaces


class EcranRapports:
    def __init__(self, page: ft.Page, service: RapportService):
        self._page, self._service = page, service
        self._dd_matiere = liste_deroulante(
            "Matière", [("tous", "Toutes les matières")] + [(m.id, m.nom) for m in service.matieres()], "tous",
            expand=True)
        self._dd_liste = liste_deroulante(
            "Liste", [("tous", "Toutes les listes")] + [(l.id, l.nom) for l in service.listes()], "tous", expand=True)
        self._dd_matiere.on_change = lambda e: self._remplir_et_actualiser()
        self._dd_liste.on_change = lambda e: self._remplir_et_actualiser()
        self._col_rapports = ft.Column(spacing=Espaces.S, controls=[])
        self._col_stats = ft.Column(spacing=Espaces.S, controls=[])
        self._remplir()

    def construire(self) -> ft.Control:
        return ft.Column(scroll=ft.ScrollMode.AUTO, expand=True, spacing=Espaces.L, controls=[
            ft.Row(spacing=Espaces.S, controls=[self._dd_matiere, self._dd_liste]),
            section("Rapports de présence", ft.Icons.INSERT_CHART_OUTLINED, self._col_rapports),
            section("Statistiques par étudiant", ft.Icons.PERSON_OUTLINE, self._col_stats),
        ])

    def _filtres(self) -> tuple[int | None, int | None]:
        return entier(self._dd_matiere.value), entier(self._dd_liste.value)

    def _remplir(self) -> None:
        matiere_id, liste_id = self._filtres()
        rapports = self._service.rapports(matiere_id, liste_id)
        self._col_rapports.controls = [self._ligne_rapport(r) for r in rapports] or [
            etat_vide(ft.Icons.INSERT_CHART_OUTLINED, "Aucun rapport de présence pour ces filtres.")]
        stats = self._service.statistiques(matiere_id, liste_id)
        self._col_stats.controls = [
            ligne([bloc_texte(f"{s.nom} {s.prenom}", s.matricule),
                   texte(f"{s.presents} / {s.total} présence(s)", couleur=Couleurs.TEXTE_DOUX, taille=13)],
                  [texte(s.taux, gras=True, couleur=Couleurs.PRIMAIRE)])
            for s in stats
        ] or [etat_vide(ft.Icons.PERSON_OUTLINE, "Aucune présence enregistrée pour ces filtres.")]

    def _remplir_et_actualiser(self) -> None:
        self._remplir()
        self._page.update()

    def _ligne_rapport(self, r: RapportResume) -> ft.Control:
        return ligne(
            [bloc_texte(f"{r.date_saisie} · {r.matiere}", f"Liste {r.liste}" + (f" · {r.code}" if r.code else "")),
             texte(f"{r.presents} présent(s) · {r.absents} absent(s)", couleur=Couleurs.TEXTE_DOUX, taille=13),
             texte(self._service.taux_rapport(r), gras=True, couleur=Couleurs.PRIMAIRE)],
            [action(ft.Icons.VISIBILITY_OUTLINED, "Voir le détail", lambda ev, x=r: self._detail(x))],
        )

    def _detail(self, rapport: RapportResume) -> None:
        lignes = self._service.detail(rapport.id)
        contenu = [
            ft.Text(f"{p.nom} {p.prenom} ({p.matricule})  —  "
                    f"{'Présent' if p.statut == 'present' else 'Absent'}", size=13,
                    color=Couleurs.SUCCES if p.statut == "present" else Couleurs.DANGER)
            for p in lignes
        ] or [ft.Text("Aucune présence enregistrée.", size=13, color=Couleurs.TEXTE_DOUX)]
        self._page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Rapport du {rapport.date_saisie}", weight=ft.FontWeight.BOLD),
            content=ft.Column(tight=True, width=480, height=360, spacing=Espaces.S,
                              scroll=ft.ScrollMode.AUTO, controls=contenu),
            actions=[ft.TextButton("Fermer", on_click=lambda e: self._page.pop_dialog())],
        ))


def creer_rapports(page: ft.Page, naviguer) -> ft.Control:
    return EcranRapports(page, RapportService()).construire()

"""Emploi du temps du Responsable, semaine par semaine."""
from __future__ import annotations

from datetime import timedelta

import flet as ft

from app_admin.services.emploi_du_temps_service import COLONNES
from app_responsable.contexte import ContexteResponsable
from app_responsable.services.seances_service import TYPES, SeancesService, debut_semaine
from app_responsable.services.tableau_de_bord_service import maintenant
from commun.utils.composants import bouton_secondaire
from commun.utils.ecran_liste import Champ, Colonne, ConfigImport, ConfigListe, EcranListe, Filtre
from commun.utils.theme import Couleurs, Espaces


class _EcranSeances(EcranListe):
    """Liste générique, mais sans boutons de modification sur les séances verrouillées."""

    def _tableau(self) -> ft.Control:
        tableau = super()._tableau()
        if self.lignes:
            for ligne, rangee in zip(self.lignes, tableau.controls[0].rows):
                if not ligne["modifiable"]:
                    rangee.cells[-1] = ft.DataCell(ft.Icon(ft.Icons.LOCK_OUTLINE, size=18, color=Couleurs.TEXTE_DOUX,
                                                           tooltip="Séance commencée ou passée"))
        return tableau


class EcranEmploiDuTemps:
    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: SeancesService | None = None):
        self._page, self._ctx, self._service = page, ctx, service or SeancesService()
        self.dimanche = debut_semaine(maintenant().date())
        self.titre = ft.Text(size=16, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE)
        self.zone = ft.Container(expand=True)
        self._charger()

    def _charger(self) -> None:
        s, a = self._service, self._ctx.compte
        self.titre.value = f"Semaine du {self.dimanche:%d/%m/%Y} au {self.dimanche + timedelta(days=6):%d/%m/%Y}"
        self.ecran = _EcranSeances(self._page, self._ctx, ConfigListe(
            nom="Emploi du temps",
            colonnes=(Colonne("jour", "Jour"), Colonne("date_fr", "Date"), Colonne("heure_debut", "Début"),
                      Colonne("heure_fin", "Fin"), Colonne("matiere", "Matière"), Colonne("type_libelle", "Type"),
                      Colonne("enseignant", "Enseignant"), Colonne("groupe", "Groupes"), Colonne("salle", "Salle"),
                      Colonne("etat_libelle", "État")),
            charger=lambda filtres: s.lister(self.dimanche, filtres),
            champs=(Champ("date_saisie", "Date", aide="JJ/MM/AAAA"), Champ("heure_debut", "Heure de début", aide="08:00"),
                    Champ("heure_fin", "Heure de fin", aide="09:30"),
                    Champ("matiere_id", "Matière", "liste", lambda ligne: s.choix("matiere")),
                    Champ("type", "Type", "liste", lambda ligne: list(TYPES)),
                    Champ("enseignant_id", "Enseignant", "liste", lambda ligne: s.choix("enseignant")),
                    Champ("salle_id", "Salle", "liste", lambda ligne: s.choix("salle")),
                    Champ("groupes_choisis", "Groupes", "cases", lambda ligne: s.choix("groupe"))),
            creer=lambda v: s.creer(a, v),
            modifier=lambda ligne, v: s.modifier(a, ligne, v),
            supprimer=lambda ligne: s.supprimer(a, ligne),
            confirmation_suppression=lambda ligne: f"Supprimer la séance {ligne['matiere']} du {ligne['date_fr']} ?",
            filtres=(Filtre("groupe", "Groupe", lambda: s.choix("groupe")),
                     Filtre("enseignant", "Enseignant", lambda: s.choix("enseignant")),
                     Filtre("salle", "Salle", lambda: s.choix("salle"))),
            importer=ConfigImport(s.analyser_import, lambda apercu: s.importer(a, apercu), COLONNES),
            recherche=None, libelle_ajout="Ajouter une séance", vide="Aucune séance cette semaine",
            titre_formulaire=lambda ligne: "Modifier la séance" if ligne else "Nouvelle séance"))
        self.zone.content = self.ecran.construire()

    def changer_semaine(self, decalage: int) -> None:
        """decalage en semaines ; 0 revient à la semaine en cours."""
        self._ctx.toucher()
        self.dimanche = (self.dimanche + timedelta(weeks=decalage)) if decalage else debut_semaine(maintenant().date())
        self._charger()
        self._page.update()

    def construire(self) -> ft.Control:
        barre = ft.Row(wrap=True, spacing=Espaces.M, controls=[
            bouton_secondaire("Semaine précédente", lambda e: self.changer_semaine(-1), icone=ft.Icons.CHEVRON_LEFT),
            bouton_secondaire("Cette semaine", lambda e: self.changer_semaine(0), icone=ft.Icons.TODAY),
            bouton_secondaire("Semaine suivante", lambda e: self.changer_semaine(1), icone=ft.Icons.CHEVRON_RIGHT),
            self.titre])
        return ft.Column(expand=True, spacing=Espaces.M, controls=[barre, self.zone])


def ecran_emploi_du_temps(page: ft.Page, ctx: ContexteResponsable) -> ft.Control:
    return EcranEmploiDuTemps(page, ctx).construire()

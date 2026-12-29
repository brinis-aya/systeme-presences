"""Écrans pédagogiques : groupes (et leurs membres), matières, emploi du temps."""
from __future__ import annotations

import flet as ft

from app_responsable.contexte import ContexteResponsable
from app_responsable.services.groupes_service import GroupesService
from app_responsable.services.matieres_service import MatieresService
from app_responsable.services.seances_service import SeancesService
from app_responsable.services.tableau_de_bord_service import JOURS_DE_COURS
from app_responsable.services.vue_semaine import semaine
from app_responsable.views.aide import paires
from commun.repositories.pedagogie_repository import PedagogieRepository
from commun.utils.composants import bouton_secondaire, etat_vide
from commun.utils.ecran_liste import Action, Champ, Colonne, ConfigImport, ConfigListe, EcranListe, Filtre
from commun.utils.theme import Couleurs, Espaces, Rayons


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


def _config_seances(page: ft.Page, ctx: ContexteResponsable, s: SeancesService, repo: PedagogieRepository) -> ConfigListe:
    a = ctx.compte
    return ConfigListe(
        nom="Emploi du temps",
        colonnes=(Colonne("jour", "Jour"), Colonne("heure_debut", "Début"), Colonne("heure_fin", "Fin"),
                  Colonne("matiere", "Matière"), Colonne("type", "Type"), Colonne("enseignant", "Enseignant"),
                  Colonne("groupe", "Groupe"), Colonne("salle", "Salle")),
        charger=s.lister,
        champs=(Champ("jour", "Jour", "liste", lambda ligne: [(j, j) for j in JOURS_DE_COURS]),
                Champ("heure_debut", "Heure de début", aide="Format HH:MM, ex. 08:00"),
                Champ("heure_fin", "Heure de fin", aide="Format HH:MM, ex. 09:30"),
                Champ("enseignant_id", "Enseignant", "liste", lambda ligne: paires(repo.choix("enseignant"))),
                Champ("matiere_id", "Matière", "liste", lambda ligne: paires(repo.choix("matiere"))),
                Champ("type_id", "Type", "liste", lambda ligne: paires(repo.choix("type"))),
                Champ("liste_id", "Groupe", "liste", lambda ligne: paires(repo.choix("groupe"))),
                Champ("salle_id", "Salle", "liste", lambda ligne: paires(repo.choix("salle")))),
        creer=lambda v: s.creer(a, v),
        modifier=lambda ligne, v: s.modifier(a, ligne, v),
        supprimer=lambda ligne: s.supprimer(a, ligne),
        confirmation_suppression=lambda ligne: f"Supprimer la séance {ligne['matiere']} ({ligne['jour']} {ligne['heure_debut']}) ?",
        filtres=(Filtre("groupe", "Groupe", lambda: paires(repo.choix("groupe"))),
                 Filtre("enseignant", "Enseignant", lambda: paires(repo.choix("enseignant"))),
                 Filtre("salle", "Salle", lambda: paires(repo.choix("salle"))),
                 Filtre("matiere", "Matière", lambda: paires(repo.choix("matiere"))),
                 Filtre("niveau", "Niveau", lambda: paires(repo.choix("niveau")))),
        importer=ConfigImport(s.analyser_import, lambda apercu: s.importer(a, apercu),
                              "jour, heure_debut, heure_fin, matiere, type, enseignant, salle, groupe"),
        recherche=None,
        libelle_ajout="Ajouter une séance",
        vide="Aucune séance dans l'emploi du temps",
        titre_formulaire=lambda ligne: "Modifier la séance" if ligne else "Nouvelle séance",
    )


def _carte_seance(seance: dict, vue: str, en_conflit: bool) -> ft.Control:
    """Une séance dans la grille : horaire, matière, et les deux autres dimensions (la cible est déjà connue)."""
    autres = [(libelle, seance[cle]) for cle, libelle in (("enseignant", "Enseignant"), ("groupe", "Groupe"), ("salle", "Salle"))
              if cle != vue]
    contenu = [
        ft.Text(f"{seance['heure_debut']} – {seance['heure_fin']}", size=12, weight=ft.FontWeight.BOLD, color=Couleurs.PRIMAIRE),
        ft.Text(seance["matiere"], size=14, weight=ft.FontWeight.W_600, color=Couleurs.TEXTE),
        ft.Text(seance["type"], size=12, color=Couleurs.TEXTE_DOUX),
        *[ft.Text(f"{libelle} : {valeur}", size=12, color=Couleurs.TEXTE_DOUX) for libelle, valeur in autres],
    ]
    if en_conflit:
        contenu.append(ft.Text("Conflit à vérifier", size=12, weight=ft.FontWeight.BOLD, color="#B91C1C"))
    return ft.Container(
        padding=Espaces.S, border_radius=Rayons.MOYEN, bgcolor=Couleurs.FOND,
        border=ft.Border.all(1, "#FCA5A5" if en_conflit else Couleurs.BORDURE),
        content=ft.Column(spacing=2, tight=True, controls=contenu))


def _grille(semaine_: dict[str, list[dict]], vue: str, conflits: set[int]) -> ft.Control:
    colonnes = []
    for jour in JOURS_DE_COURS:
        cartes = [_carte_seance(s, vue, s["id"] in conflits) for s in semaine_.get(jour, [])]
        colonnes.append(ft.Container(
            width=200, padding=Espaces.S, border_radius=Rayons.MOYEN, bgcolor=Couleurs.CARTE,
            border=ft.Border.all(1, Couleurs.BORDURE),
            content=ft.Column(spacing=Espaces.S, controls=[
                ft.Text(jour, weight=ft.FontWeight.BOLD, color=Couleurs.TEXTE),
                *(cartes or [ft.Text("Aucune séance", size=12, color=Couleurs.TEXTE_DOUX)])])))
    return ft.Row(scroll=ft.ScrollMode.AUTO, spacing=Espaces.S, vertical_alignment=ft.CrossAxisAlignment.START, controls=colonnes)


class EcranEmploisDuTemps:
    """Emploi du temps : liste filtrable (écran générique) ou semaine par enseignant, par groupe ou par salle."""

    VUES_AFFICHAGE = (("liste", "Liste"), ("enseignant", "Semaine par enseignant"),
                      ("groupe", "Semaine par groupe"), ("salle", "Semaine par salle"))

    def __init__(self, page: ft.Page, ctx: ContexteResponsable, service: SeancesService, repo: PedagogieRepository):
        self._page, self._ctx, self._service, self._repo = page, ctx, service, repo
        self._affichage = ft.Dropdown(label="Affichage", width=250, dense=True, value="liste", editable=False,
                                      options=[ft.DropdownOption(key=k, text=t) for k, t in self.VUES_AFFICHAGE],
                                      on_select=self._changer_affichage)
        self._cible = ft.Dropdown(label="Choix", width=300, dense=True, editable=False, enable_filter=True,
                                  visible=False, on_select=self._rafraichir_semaine)
        self._zone = ft.Container(expand=True)
        self._zone.content = self._vue_liste()

    def construire(self) -> ft.Control:
        return ft.Column(expand=True, spacing=Espaces.M, controls=[
            ft.Row(wrap=True, spacing=Espaces.M, run_spacing=Espaces.S, controls=[self._affichage, self._cible]),
            self._zone])

    def _vue_liste(self) -> ft.Control:
        return EcranListe(self._page, self._ctx, _config_seances(self._page, self._ctx, self._service, self._repo)).construire()

    def _choix(self, vue: str) -> list[tuple[str, str]]:
        source = {"enseignant": "enseignant", "groupe": "groupe", "salle": "salle"}[vue]
        return paires(self._repo.choix(source))

    def _changer_affichage(self, e=None) -> None:
        vue = self._affichage.value or "liste"
        if vue == "liste":
            self._cible.visible = False
            self._zone.content = self._vue_liste()
        else:
            choix = self._choix(vue)
            self._cible.options = [ft.DropdownOption(key=k, text=t) for k, t in choix]
            self._cible.value = choix[0][0] if choix else None
            self._cible.visible = True
            self._rafraichir_semaine()
            return
        self._page.update()

    def _rafraichir_semaine(self, e=None) -> None:
        vue, cible = self._affichage.value, self._cible.value
        if vue == "liste":
            return
        if not cible:
            self._zone.content = etat_vide(ft.Icons.CALENDAR_MONTH_OUTLINED, "Aucune cible disponible",
                                           "Ajoutez d'abord un enseignant, un groupe ou une salle.")
        else:
            seances = [dict(r) for r in self._repo.lister_seances()]
            semaine_ = semaine(seances, vue, int(cible))
            conflits = self._service.seances_en_conflit()
            self._zone.content = _grille(semaine_, vue, conflits)
        self._page.update()


def ecran_emplois_du_temps(page: ft.Page, ctx: ContexteResponsable, service: SeancesService | None = None,
                           repo: PedagogieRepository | None = None) -> ft.Control:
    return EcranEmploisDuTemps(page, ctx, service or SeancesService(), repo or PedagogieRepository()).construire()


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

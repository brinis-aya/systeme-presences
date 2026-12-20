"""Référentiels du Responsable (niveaux, spécialités, matières, salles) : dépôt SQL, règles et écran.

Base de test fictive uniquement, créée à partir de schema.sql. Aucun appel à la vraie base.
"""
import flet as ft
import pytest

from app_responsable.navigation import SECTIONS
from app_responsable.services.referentiel_service import (
    MATIERES, NIVEAUX, SALLES, SPECIALITES, ErreurReferentiel, ReferentielService, regle_niveau,
)
from app_responsable.views.referentiel_view import EcranReferentiel
from commun.database.connexion import connecter
from commun.database.init_db import creer_base
from commun.repositories.referentiel_repository import TABLES_REFERENTIELLES, ReferentielRepository
from tests.outils_ui import FaussePage, texte_bandeau
from tests.test_coque import textes


@pytest.fixture
def chemin(tmp_path):
    p = creer_base(tmp_path / "ref.db")
    cx = connecter(p)
    cx.executescript("""
        INSERT INTO niveau(id,nom) VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite(id,nom) VALUES (1,'ISI'),(2,'Réseau');
        INSERT INTO matiere(id,nom) VALUES (1,'Algo'),(2,'Bases de données');
        INSERT INTO salle(id,nom) VALUES (1,'B2'),(2,'A1');
        INSERT INTO type_seance(id,valeur) VALUES (1,'TP'),(2,'TD'),(3,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES (1,'A','B','a@x.dz','a_1','h');
        INSERT INTO liste(id,nom,niveau_id,specialite_id) VALUES (1,'M1_ISI',2,1);
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
            VALUES (1,'Lundi','08:00','09:30',1,1,1,3,1);
    """)
    cx.commit()
    cx.close()
    return p


def service(chemin, config):
    return ReferentielService(config, ReferentielRepository(config.table, fabrique_connexion=lambda: connecter(chemin)))


def noms(elements):
    return [e.nom for e in elements]


def element(svc, nom):
    return next(e for e in svc.lister() if e.nom == nom)


# ----- dépôt SQL ------------------------------------------------------------
def test_table_hors_liste_refusee():
    with pytest.raises(ValueError):
        ReferentielRepository("etudiant")
    assert set(TABLES_REFERENTIELLES) == {"niveau", "specialite", "matiere", "salle"}


def test_depot_ajouter_modifier_supprimer(chemin):
    repo = ReferentielRepository("salle", fabrique_connexion=lambda: connecter(chemin))
    repo.ajouter("C3")
    c3 = next(e for e in repo.lister() if e.nom == "C3")
    repo.modifier(c3.id, "C4")
    assert "C4" in noms(repo.lister()) and "C3" not in noms(repo.lister())
    repo.supprimer(c3.id)
    assert "C4" not in noms(repo.lister())


# ----- règles du service ----------------------------------------------------
def test_liste_triee_et_filtree_sans_casse_ni_accents_piegeurs(chemin):
    svc = service(chemin, SPECIALITES)
    assert noms(svc.lister()) == ["ISI", "Réseau"]
    assert noms(svc.lister("RÉSEAU")) == ["Réseau"]
    assert noms(svc.lister("   ")) == ["ISI", "Réseau"]
    assert svc.lister("%") == []          # le caractère % n'est pas un joker


def test_nom_vide_refuse(chemin):
    with pytest.raises(ErreurReferentiel, match="obligatoire"):
        service(chemin, MATIERES).ajouter("   ")


def test_doublon_refuse_sans_tenir_compte_de_la_casse(chemin):
    with pytest.raises(ErreurReferentiel, match="Il existe déjà"):
        service(chemin, MATIERES).ajouter("algo")


def test_modifier_garde_son_propre_nom(chemin):
    svc = service(chemin, MATIERES)
    svc.modifier(element(svc, "Algo"), "algo")          # même élément : pas un doublon
    assert "algo" in noms(svc.lister())


def test_modifier_refuse_le_nom_d_un_autre_element(chemin):
    svc = service(chemin, MATIERES)
    with pytest.raises(ErreurReferentiel, match="Il existe déjà"):
        svc.modifier(element(svc, "Algo"), "Bases de données")


def test_niveau_normalise_et_valide(chemin):
    svc = service(chemin, NIVEAUX)
    svc.ajouter(" d2 ")
    assert "D2" in noms(svc.lister())
    with pytest.raises(ErreurReferentiel, match="Un niveau doit être"):
        svc.ajouter("M3")
    with pytest.raises(ErreurReferentiel, match="Il existe déjà"):
        svc.ajouter("m1")                                 # M1 existe déjà


def test_regle_niveau_valeurs_prevues():
    for valeur in ("L1", "L2", "L3", "M1", "M2", "D1", "D2", "D3"):
        assert regle_niveau(valeur) == valeur
    for valeur in ("L4", "M3", "D4", "M0", "Licence"):
        with pytest.raises(ErreurReferentiel):
            regle_niveau(valeur)


def test_suppression_refusee_si_element_utilise(chemin):
    svc = service(chemin, MATIERES)
    with pytest.raises(ErreurReferentiel, match="utilisé par d'autres données"):
        svc.supprimer(element(svc, "Algo"))               # utilisée par la séance 1
    assert "Algo" in noms(svc.lister())


def test_suppression_autorisee_si_element_libre(chemin):
    svc = service(chemin, SALLES)
    svc.supprimer(element(svc, "A1"))
    assert "A1" not in noms(svc.lister())


# ----- écran ------------------------------------------------------------------
def ecran_matieres(page, chemin):
    return EcranReferentiel(page, service(chemin, MATIERES), titre="Matières", icone=ft.Icons.MENU_BOOK_OUTLINED,
                            etiquette="Nom de la matière", indication="Ex. Algo")


def test_ecran_affiche_et_filtre(chemin):
    page = FaussePage()
    ecran = ecran_matieres(page, chemin)
    racine = ecran.construire()
    assert "Algo" in textes(racine) and "Bases de données" in textes(racine)
    ecran._recherche.value = "algo"
    ecran._sur_recherche()
    assert "Algo" in textes(racine) and "Bases de données" not in textes(racine)


def test_formulaire_refuse_doublon_puis_ajoute(chemin):
    page = FaussePage()
    ecran = ecran_matieres(page, chemin)
    ecran.construire()
    ecran._ouvrir_formulaire(None)
    dialogue = page.dialogue
    champ = dialogue.content.controls[1]
    bandeau = dialogue.content.controls[2]
    champ.value = "algo"
    dialogue.actions[1].on_click(None)
    assert page.dialogue is dialogue and "Il existe déjà" in texte_bandeau(bandeau)
    champ.value = "Réseaux avancés"
    dialogue.actions[1].on_click(None)
    assert page.dialogue is None
    assert "Réseaux avancés" in noms(ecran._service.lister())
    assert texte_bandeau(ecran._bandeau) == "Élément ajouté."


def test_suppression_passe_par_confirmation(chemin):
    page = FaussePage()
    ecran = EcranReferentiel(page, service(chemin, SALLES), titre="Salles", icone=ft.Icons.MEETING_ROOM_OUTLINED,
                             etiquette="Nom de la salle", indication="Ex. B2")
    racine = ecran.construire()
    ecran._demander_suppression(element(ecran._service, "A1"))
    assert page.dialogue is not None                      # rien n'est supprimé avant confirmation
    assert "A1" in noms(ecran._service.lister())
    page.dialogue.actions[1].on_click(None)               # bouton « Supprimer »
    assert "A1" not in textes(racine)
    assert texte_bandeau(ecran._bandeau) == "« A1 » supprimé."


def test_navigation_branche_les_quatre_ecrans():
    branches = {s.cle for s in SECTIONS if s.fabrique is not None}
    assert branches == {"tableau_de_bord", "etudiants", "enseignants", "listes", "emplois_du_temps", "matieres",
                        "salles", "niveaux_specialites", "rapports"}

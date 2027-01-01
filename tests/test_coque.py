import dataclasses

import flet as ft
import pytest

from app_responsable.navigation import SECTIONS
from commun.utils.coque import CoquePrincipale, LARGEUR_DEPLIEE, LARGEUR_REPLIEE, ecran_en_preparation
from commun.utils.navigation import Section, grouper, valider_sections
from tests.outils_ui import FaussePage

CLES = ["tableau_de_bord", "etudiants", "enseignants", "listes", "emplois_du_temps", "matieres", "salles", "niveaux_specialites",
        "notifications", "pv", "historique_corrections", "rapports", "parametres", "profil"]
TITRES = ["Tableau de bord", "Consultation des étudiants", "Consultation des enseignants", "Gestion des listes", "Gestion des emplois du temps",
          "Gestion des matières", "Consultation des salles", "Consultation des niveaux et spécialités",
          "Notifications", "Procès-verbaux (PV)", "Historique des corrections", "Consultation des rapports",
          "Paramètres des seuils", "Mon profil"]


# les tests de la coque n'ont pas besoin des vrais écrans (ni de la base) : on retire les fabriques
SECTIONS_SANS_ECRAN = tuple(dataclasses.replace(s, fabrique=None) for s in SECTIONS)


def coque(largeur=1400, sections=SECTIONS_SANS_ECRAN, **kw):
    page, sorties = FaussePage(largeur), []
    c = CoquePrincipale(page, nom_systeme="Système de Présence", role="Responsable", nom_utilisateur="admin",
                        sections=sections, on_deconnexion=lambda: sorties.append(1), **kw)
    c.construire()
    return page, c, sorties


def parcourir(ctrl, visite=None):
    visite = [] if visite is None else visite
    visite.append(ctrl)
    for nom in ("controls", "content"):
        enfant = getattr(ctrl, nom, None)
        for e in (enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []):
            parcourir(e, visite)
    for nom in ("title",):
        pass
    return visite


def textes(ctrl):
    return [c.value for c in parcourir(ctrl) if isinstance(c, ft.Text)]


def par_cle(ctrl, cle):
    return next((c for c in parcourir(ctrl) if getattr(c, "key", None) is not None and getattr(c.key, "value", c.key) == cle), None)


# ---------- déclaration des sections --------------------------------------------------------
def test_les_sections_dans_l_ordre():
    assert [s.cle for s in SECTIONS] == CLES
    assert [s.titre for s in SECTIONS] == TITRES
    assert all(s.libelle and s.sous_titre and s.icone and s.perimetre for s in SECTIONS)
    assert len({s.icone for s in SECTIONS}) == 14                 # une icône distincte par section


def test_groupes_du_menu_dans_l_ordre():
    assert [(g, [s.cle for s in l]) for g, l in grouper(SECTIONS)] == [
        ("", ["tableau_de_bord"]), ("Gestion", ["etudiants", "enseignants", "listes"]),
        ("Organisation", ["emplois_du_temps", "matieres", "salles", "niveaux_specialites"]), ("Suivi & contrôle", ["notifications", "pv", "historique_corrections"]), ("Analyse", ["rapports"]),
        ("Configuration", ["parametres", "profil"])]


def test_validation_des_sections():
    with pytest.raises(ValueError):
        valider_sections([])
    with pytest.raises(ValueError):
        valider_sections([Section("a", "A", "A", "", ft.Icons.HOME), Section("a", "B", "B", "", ft.Icons.HOME)])


# ---------- navigation ------------------------------------------------------------------------------
def test_section_initiale_par_defaut_et_choisie():
    assert coque()[1].section_active.cle == "tableau_de_bord"
    assert coque(section_initiale="salles")[1].section_active.cle == "salles"
    with pytest.raises(KeyError):
        coque(section_initiale="inconnue")


@pytest.mark.parametrize("cle,titre", list(zip(CLES, TITRES)))
def test_naviguer_change_le_titre_et_la_zone_centrale(cle, titre):
    page, c, _ = coque()
    avant = page.nb_updates
    c.naviguer(cle)
    assert c.section_active.cle == cle and page.nb_updates == avant + 1
    assert par_cle(c._racine, "titre-section").value == titre
    assert par_cle(c._racine, f"vue-{cle}") is not None and f"Cette section sera migrée" in " ".join(textes(c._commutateur))


def test_navigation_inconnue_refusee_sans_changer_l_etat():
    _, c, _ = coque()
    with pytest.raises(KeyError):
        c.naviguer("nimporte")
    assert c.section_active.cle == "tableau_de_bord"


def test_un_seul_element_actif_dans_le_menu():
    _, c, _ = coque()
    c.naviguer("listes")
    actifs = [cle for cle in CLES if par_cle(c._racine, f"nav-{cle}").gradient is not None]
    assert actifs == ["listes"]


def test_clic_sur_un_element_du_menu_navigue():
    _, c, _ = coque()
    par_cle(c._racine, "nav-rapports").on_click(None)
    assert c.section_active.cle == "rapports"


def test_ecran_branche_via_fabrique_remplace_l_ecran_en_preparation():
    perso = tuple(dataclasses.replace(s, fabrique=(lambda page, naviguer: ft.Text("ÉCRAN RÉEL")) if s.cle == "salles" else None)
                  for s in SECTIONS)
    _, c, _ = coque(sections=perso, section_initiale="salles")
    assert "ÉCRAN RÉEL" in textes(c._commutateur) and not any("sera migrée" in t for t in textes(c._commutateur))
    c.naviguer("listes")
    assert any("sera migrée" in t for t in textes(c._commutateur))


def test_ecran_en_preparation_sans_donnee_ni_bouton():
    ecran = ecran_en_preparation(SECTIONS[1])
    assert not any(isinstance(c, (ft.Button, ft.OutlinedButton, ft.TextButton, ft.IconButton)) for c in parcourir(ecran))
    assert SECTIONS[1].perimetre in textes(ecran)


# ---------- sidebar rétractable et responsive ------------------------------------------------------------
def test_bureau_deplie_puis_replie_puis_deplie():
    page, c, _ = coque(1400)
    assert not c.replie and c._cadre_sidebar.width == LARGEUR_DEPLIEE
    assert "Système de Présence" in textes(c._cadre_sidebar) and "Étudiants" in textes(c._cadre_sidebar)
    c.basculer_menu()
    assert c.replie and c._cadre_sidebar.width == LARGEUR_REPLIEE
    assert "Étudiants" not in textes(c._cadre_sidebar) and par_cle(c._racine, "nav-etudiants").tooltip == "Étudiants"
    c.basculer_menu()
    assert not c.replie and c._cadre_sidebar.width == LARGEUR_DEPLIEE


def test_tablette_repliee_par_defaut_et_depliable():
    _, c, _ = coque(900)
    assert c.replie and c._cadre_sidebar.width == LARGEUR_REPLIEE
    c.basculer_menu()
    assert not c.replie


def test_le_choix_de_l_utilisateur_survit_a_un_redimensionnement_du_meme_mode():
    page, c, _ = coque(1400)
    c.basculer_menu()
    page.width = 1800
    c.redimensionner()
    assert c.replie


def test_mobile_tiroir():
    page, c, _ = coque(500)
    assert isinstance(c._racine.content, ft.Stack) and len(c._racine.content.controls) == 1 and not c.tiroir_ouvert
    c.basculer_menu()
    assert c.tiroir_ouvert and len(c._racine.content.controls) == 3
    assert par_cle(c._racine, "tiroir") is not None and par_cle(c._racine, "voile-tiroir") is not None
    par_cle(c._racine, "voile-tiroir").on_click(None)                    # toucher le voile ferme le tiroir
    assert not c.tiroir_ouvert and len(c._racine.content.controls) == 1
    c.basculer_menu()
    par_cle(c._racine, "nav-salles").on_click(None)                      # choisir une section ferme le tiroir
    assert not c.tiroir_ouvert and c.section_active.cle == "salles"


@pytest.mark.parametrize("de,vers,type_racine", [(1400, 500, ft.Stack), (500, 1400, ft.Row), (1400, 900, ft.Row)])
def test_changement_de_mode_reconstruit_la_structure_et_garde_la_section(de, vers, type_racine):
    page, c, _ = coque(de)
    c.naviguer("matieres")
    page.width = vers
    c.redimensionner()
    assert isinstance(c._racine.content, type_racine) and c.section_active.cle == "matieres"


def test_changement_de_largeur_dans_le_meme_mode_ne_reconstruit_pas():
    page, c, _ = coque(1400)
    avant = page.nb_updates
    page.width = 1600
    c.redimensionner()
    assert page.nb_updates == avant


def test_profil_et_barre_superieure():
    _, c, _ = coque(1400)
    assert par_cle(c._racine, "profil-nom").value == "admin" and "Responsable" in textes(c._cadre_barre)
    assert "Vue d'ensemble du système" in textes(c._cadre_barre)
    _, m, _ = coque(500)
    assert par_cle(m._racine, "profil-nom") is None and "Vue d'ensemble du système" not in textes(m._cadre_barre)
    assert "A" in textes(coque()[1]._cadre_barre)           # initiale de l'avatar


# ---------- déconnexion --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("declencheur", ["nav-deconnexion", "bouton-deconnexion"])
def test_deconnexion_avec_confirmation(declencheur):
    page, c, sorties = coque()
    par_cle(c._racine, declencheur).on_click(None)
    assert page.dialogue.title.value == "Déconnexion" and page.dialogue.content.value == "Êtes-vous sûr de vouloir vous déconnecter ?"
    page.dialogue.actions[0].on_click(None)
    assert sorties == [] and page.dialogue is None
    par_cle(c._racine, declencheur).on_click(None)
    page.dialogue.actions[1].on_click(None)
    assert sorties == [1]


def test_deconnexion_depuis_le_tiroir_ferme_le_tiroir():
    page, c, sorties = coque(500)
    c.basculer_menu()
    c.demander_deconnexion()
    assert not c.tiroir_ouvert and page.dialogue is not None


def test_les_ecrans_recoivent_la_page_et_la_navigation():
    recus = []
    perso = tuple(dataclasses.replace(s, fabrique=(lambda page, naviguer: (recus.append((page, naviguer)), ft.Text("x"))[1]) if s.cle == "listes" else None)
                  for s in SECTIONS)
    page, c, _ = coque(sections=perso, section_initiale="listes")
    assert recus and recus[0][0] is page
    recus[0][1]("rapports")                                      # un écran peut demander une autre section
    assert c.section_active.cle == "rapports"

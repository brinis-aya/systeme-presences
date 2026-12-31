"""Navigation de l'application Enseignant : déclaration des sections et affichage dans la coque commune."""
import dataclasses

import pytest

from app_enseignant.navigation import CLES, creer_sections
from commun.utils.coque import CoquePrincipale
from commun.utils.navigation import grouper, valider_sections
from tests.outils_ui import FaussePage


def test_les_sections_dans_l_ordre():
    sections = creer_sections(1)
    assert [s.cle for s in sections] == list(CLES)
    assert all(s.libelle and s.titre and s.sous_titre and s.icone and s.fabrique for s in sections)
    assert len({s.icone for s in sections}) == 6
    valider_sections(sections)


def test_groupes_du_menu():
    assert [(g, [s.cle for s in l]) for g, l in grouper(creer_sections(1))] == [
        ("", ["tableau_de_bord"]),
        ("Enseignement", ["emploi_du_temps"]),
        ("Présences", ["saisie_presence"]),
        ("Enseignement", ["etudiants"]),
        ("Compte", ["notifications", "profil"]),
    ]


@pytest.mark.parametrize("largeur", [1400, 900, 500])
def test_la_coque_affiche_chaque_section(largeur):
    sections = tuple(dataclasses.replace(s, fabrique=None) for s in creer_sections(1))   # sans base de données
    page = FaussePage(largeur)
    coque = CoquePrincipale(page, nom_systeme="Système de Présence", role="Enseignant",
                            nom_utilisateur="Aya MEKEMECHE", sections=sections, on_deconnexion=lambda: None)
    coque.construire()
    assert coque.section_active.cle == "tableau_de_bord"
    for cle in CLES:
        coque.naviguer(cle)
        assert coque.section_active.cle == cle
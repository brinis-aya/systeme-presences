"""Mes étudiants (Enseignant) : cartes par liste, détail, recherche, export (sur une base de test)."""
import asyncio

import flet as ft
import pytest

from app_enseignant.views.etudiants_view import EtudiantsView
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from tests.outils_ui import FaussePage


def parcourir(ctrl, visite=None):
    visite = [] if visite is None else visite
    visite.append(ctrl)
    for nom in ("controls", "content", "rows", "cells", "columns", "label"):
        enfant = getattr(ctrl, nom, None)
        for e in (enfant if isinstance(enfant, list) else [enfant] if enfant is not None else []):
            parcourir(e, visite)
    return visite


def textes(ctrl):
    return [c.value for c in parcourir(ctrl) if isinstance(c, ft.Text)]


def par_cle(ctrl, cle):
    return next((c for c in parcourir(ctrl) if getattr(c, "key", None) is not None
                 and getattr(c.key, "value", c.key) == cle), None)


class PageAsync(FaussePage):
    """FaussePage qui exécute vraiment les tâches asynchrones et accepte des services."""

    def __init__(self, largeur=1280):
        super().__init__(largeur)
        self.services = []

    def run_task(self, coro_fn, *args):
        return asyncio.run(coro_fn(*args))


class FauxSelecteur:
    def __init__(self, echec=False):
        self.appels, self.echec = [], echec

    async def save_file(self, **kw):
        if self.echec:
            raise RuntimeError("boum")
        self.appels.append(kw)


@pytest.fixture
def base(tmp_path, monkeypatch):
    chemin = creer_base(tmp_path / "test.db")
    monkeypatch.setenv(VARIABLE_ENV, str(chemin))
    cx = connecter(chemin)
    cx.executescript("""
        INSERT INTO niveau VALUES (1,'L3'),(2,'M1');
        INSERT INTO specialite VALUES (1,'ISI'),(2,'Reseaux');
        INSERT INTO matiere VALUES (1,'Algo');
        INSERT INTO salle VALUES (1,'B2');
        INSERT INTO type_seance VALUES (1,'COUR');
        INSERT INTO enseignant(id,nom,prenom,email,username,mot_de_passe) VALUES
            (1,'A','B','a@x.dz','a_1','h'),(2,'C','D','c@x.dz','c_2','h');
        INSERT INTO etudiant(id,matricule,nom,prenom,niveau_id,specialite_id) VALUES
            (1,'0011','ZIANI','Sara',2,1),(2,'0012','AMRANI','Omar',2,1),
            (3,'0013','BENALI','Lina',1,2),(4,'0014','HADJ','Yacine',2,2);
        INSERT INTO liste VALUES (1,'M1 ISI G1',2,1),(2,'L3 Reseaux G1',1,2),(3,'Autre',2,2);
        INSERT INTO liste_etudiant VALUES (1,1),(1,2),(2,3),(3,4);
        INSERT INTO seance(id,jour,heure_debut,heure_fin,enseignant_id,matiere_id,salle_id,type_id,liste_id)
            VALUES (1,'Lundi','08:00','09:30',1,1,1,1,1),(2,'Mardi','08:00','09:30',1,1,1,1,2),
                   (3,'Jeudi','08:00','09:30',2,1,1,1,3);
    """)
    cx.commit()
    cx.close()


def vue(id_enseignant=1, selecteur=None):
    page = PageAsync()
    v = EtudiantsView(page, id_enseignant)
    if selecteur is not None:
        v.telechargeur._selecteur = selecteur      # remplace le sélecteur de fichier réel
    return page, v


def test_une_carte_par_liste_de_l_enseignant(base):
    page, v = vue(1)
    contenu = textes(v.racine)
    assert par_cle(v.racine, "liste-M1 ISI G1") and par_cle(v.racine, "liste-L3 Reseaux G1")
    assert par_cle(v.racine, "liste-Autre") is None          # liste d'un autre enseignant
    assert "2 liste(s)" in contenu
    assert "Niveau : M1" in contenu and "Spécialité : ISI" in contenu and "2 étudiant(s)" in contenu
    assert "Mes étudiants" not in contenu                    # titre dans la barre supérieure
    assert list(v.groupes) == ["L3 Reseaux G1", "M1 ISI G1"]  # triées par niveau


def test_enseignant_sans_liste(base):
    page, v = vue(99)
    assert "Aucune liste d'étudiants" in textes(v.racine)


def test_clic_sur_une_carte_affiche_les_etudiants(base):
    page, v = vue(1)
    par_cle(v.racine, "liste-M1 ISI G1").on_click(None)
    contenu = textes(v.racine)
    assert v.groupe_ouvert == "M1 ISI G1"
    assert "AMRANI" in contenu and "ZIANI" in contenu and "BENALI" not in contenu
    assert "2 étudiant(s) trouvé(s) sur 2" in contenu
    assert "M1 ISI G1" in textes(par_cle(v.racine, "titre-liste"))      # nom à côté du bouton retour
    assert par_cle(v.racine, "export-excel").tooltip == "Exporter en Excel"
    assert par_cle(v.racine, "export-pdf").tooltip == "Exporter en PDF"
    assert par_cle(v.racine, "tableau-etudiants") is not None


def test_recherche_dans_la_liste(base):
    page, v = vue(1)
    v._ouvrir_liste("M1 ISI G1")
    v.recherche.value = "omar"
    v._actualiser_tableau()
    assert "1 étudiant(s) trouvé(s) sur 2" in textes(v.racine) and "ZIANI" not in textes(v.racine)
    v.recherche.value = "zzz"
    v._actualiser_tableau()
    assert "Aucun étudiant trouvé." in textes(v.racine)


def test_retour_aux_listes(base):
    page, v = vue(1)
    v._ouvrir_liste("M1 ISI G1")
    avant = page.nb_updates
    par_cle(v.racine, "retour-listes").on_click(None)
    assert v.groupe_ouvert is None and par_cle(v.racine, "section-listes") and page.nb_updates > avant


@pytest.mark.parametrize("fmt, ext, debut", [("xlsx", "xlsx", b"PK"), ("pdf", "pdf", b"%PDF")])
def test_export_envoie_le_fichier_complet(base, fmt, ext, debut):
    sel = FauxSelecteur()
    page, v = vue(1, sel)
    v._ouvrir_liste("M1 ISI G1")
    v.recherche.value = "omar"                                # la recherche n'affecte pas l'export
    v._exporter(fmt)
    assert len(sel.appels) == 1
    appel = sel.appels[0]
    assert appel["file_name"] == f"etudiants_M1_ISI_G1.{ext}" and appel["src_bytes"].startswith(debut)
    assert "prêt" in v.bandeau.content.controls[1].value


def test_export_en_echec_affiche_une_erreur(base):
    page, v = vue(1, FauxSelecteur(echec=True))
    v._ouvrir_liste("M1 ISI G1")
    v._exporter("pdf")
    assert "Export impossible" in v.bandeau.content.controls[1].value
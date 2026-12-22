"""Tests des exports de présence avec le schéma de référence."""

from contextlib import closing
from datetime import datetime
from io import BytesIO
from pathlib import Path
import sqlite3

import pytest
from openpyxl import load_workbook

from app_enseignant.services.fiche_presence_service import FichePresenceService
from app_enseignant.services import export_fiche_presence_service as ex

RACINE = Path(__file__).resolve().parents[1]
MAINTENANT = datetime(2026, 12, 21, 10, 0)


@pytest.fixture
def base_reference(tmp_path, monkeypatch):
    chemin = tmp_path / "reference_test.db"

    scripts = (
        RACINE / "commun/database/schema-reference.sql",
        RACINE / "tests/donnees/donnees-test.sql",
        RACINE / "commun/database/ajout-minutes-correction.sql",
    )

    with closing(sqlite3.connect(chemin)) as cx:
        for script in scripts:
            cx.executescript(script.read_text(encoding="utf-8"))

    monkeypatch.setenv("PRESENCES_DB", str(chemin))
    return chemin


@pytest.fixture
def fiche(base_reference):
    return FichePresenceService().obtenir_fiche(1, 1)


def test_entetes_et_lignes(fiche):
    assert ex.entetes(fiche) == [
        "Matricule", "Nom", "Prénom",
        "21/12\n2026", "P", "R", "A", "Taux"
    ]
    assert len(ex.lignes(fiche)) == 3

def test_excel(fiche):
    contenu = ex.exporter_excel(fiche, MAINTENANT)
    classeur = load_workbook(BytesIO(contenu))
    valeurs = [
        cellule.value
        for ligne in classeur.active.iter_rows()
        for cellule in ligne
    ]
    assert "TEST001" in valeurs


def test_pdf(fiche):
    assert ex.exporter_pdf(fiche, MAINTENANT).startswith(b"%PDF")


def test_nom_de_fichier(fiche):
    assert ex.nom_fichier(fiche, "pdf").endswith(".pdf")


def test_sans_presence(base_reference):
    with closing(sqlite3.connect(base_reference)) as cx:
        cx.execute("DELETE FROM presence")
        cx.commit()

    fiche = FichePresenceService().obtenir_fiche(1, 1)
    assert all(
        cellule.implicite
        for ligne in fiche.lignes
        for cellule in ligne.cellules
    )

def test_sortie_non_badgee_compte_comme_presence():
    from app_enseignant.models.fiche_presence import (
        CellulePresence, LigneEtudiant,
    )

    ligne = LigneEtudiant(
        etudiant_id=1,
        matricule="TEST",
        nom="Test",
        prenom="Etudiant",
        cellules=(
            CellulePresence(1, "sortie_non_badgee"),
            CellulePresence(2, "absent"),
        ),
    )

    assert ligne.nb_present == 1
    assert ligne.nb_absent == 1
    assert ligne.taux_presence == 50.0
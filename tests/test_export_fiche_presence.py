"""Export Excel / PDF de la fiche de présence."""
from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import load_workbook

from app_enseignant.controllers.fiche_presence_controller import FichePresenceController
from app_enseignant.services import export_fiche_presence_service as ex
from commun.database.connexion import VARIABLE_ENV, connecter
from commun.database.init_db import creer_base
from tests.test_fiche_presence_view import base  # noqa: F401  (même jeu de données)

MAINTENANT = datetime(2026, 12, 20, 11, 0)


@pytest.fixture
def fiche(base):  # noqa: F811
    return FichePresenceController(1).charger_fiche(1)


def test_entetes_et_lignes(fiche):
    assert ex.entetes(fiche) == ["Matricule", "Nom", "Prénom", "05/10\n2026", "12/10\n2026",
                                 "P", "R", "A", "Taux"]
    l = ex.lignes(fiche)
    assert l[0] == ("0008737525", "AMRANI", "Omar", "A", "P", "1", "0", "1", "50 %")
    assert l[1] == ("0011537211", "BENALI", "Sara", "P", "R 12'", "1", "1", "0", "100 %")
    assert l[2][3:5] == ("A", "A")


def test_excel(fiche):
    classeur = load_workbook(BytesIO(ex.exporter_excel(fiche, MAINTENANT)))
    valeurs = [[c.value for c in ligne] for ligne in classeur.active.iter_rows()]
    plat = [v for ligne in valeurs for v in ligne]
    assert "Fiche de présence — Algo (COUR) — M1 ISI G1" in plat
    assert "R 12'" in plat and "0011537211" in plat      # le matricule garde ses zéros


def test_pdf(fiche):
    contenu = ex.exporter_pdf(fiche, MAINTENANT)
    assert contenu.startswith(b"%PDF")


def test_nom_de_fichier(fiche):
    assert ex.nom_fichier(fiche, "pdf") == "presences_Algo_COUR_M1_ISI_G1.pdf"


def test_sans_aucune_date(base):  # noqa: F811
    cx = connecter(base)
    cx.execute("DELETE FROM rapport"); cx.commit(); cx.close()
    fiche = FichePresenceController(1).charger_fiche(1)
    assert ex.entetes(fiche)[-4:] == ["P", "R", "A", "Taux"]
    assert ex.lignes(fiche)[0][-1] == "—"
    assert ex.exporter_pdf(fiche, MAINTENANT).startswith(b"%PDF")
    assert ex.exporter_excel(fiche, MAINTENANT)[:2] == b"PK"
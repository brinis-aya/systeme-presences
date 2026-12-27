"""Responsable : rapports (8 modèles, filtres, période, tendance) et exports Excel / PDF."""
import io

import pytest
from openpyxl import load_workbook

from app_responsable.services.rapport_service import FiltresRapport, RapportService
from commun.metier import ErreurMetier
from tests.outils_responsable import base  # noqa: F401  (fixture)


def generer(**filtres):
    return RapportService().generer(FiltresRapport(**filtres))


def test_rapport_general_et_synthese(base):
    r = generer(type="general")
    assert (r.synthese["presents"], r.synthese["absents"], r.synthese["taux_presence"]) == (1, 1, 50)
    assert r.synthese["seances"] == 1 and r.synthese["etudiants"] == 2
    assert r.colonnes[0] == "Date" and r.lignes[0][-1] == 50 and r.periode == "Toutes les périodes"


def test_rapport_par_etudiant_avec_taux_sans_donnee(base):
    taux = {ligne[0]: ligne[-1] for ligne in generer(type="etudiant").lignes}
    assert taux == {"0011537211": 100, "0008737525": 0, "0009999999": "—"}


def test_rapport_par_groupe_et_par_matiere(base):
    groupe = generer(type="groupe").lignes[0]
    assert groupe[0] == "M1_ISI" and groupe[2] == 2 and groupe[5] == 50
    par_matiere = {ligne[0]: ligne for ligne in generer(type="matiere").lignes}
    assert par_matiere["Algo"][1:] == (1, 1, 1, 50)
    assert par_matiere["Bases de données"][-1] == "—"


def test_rapport_salle_et_enseignant_heures(base):
    salle = {ligne[0]: ligne for ligne in generer(type="salle").lignes}
    assert salle["M1"][3] == 1.5 and salle["M1"][4] == 4
    enseignant = {ligne[0]: ligne for ligne in generer(type="enseignant").lignes}
    assert enseignant["Bouzid Ali"][2:4] == (1, 1.5)


def test_periode_et_filtres_hors_donnees(base):
    vide = generer(type="general", du="2030-01-01")
    assert vide.lignes == () and vide.synthese["taux_presence"] is None and vide.periode == "Du 2030-01-01 au aujourd’hui"
    assert generer(type="general", niveau_id=1).lignes == ()      # le groupe est en M1 (niveau 2)


def test_controles_des_filtres(base):
    with pytest.raises(ErreurMetier, match="Date invalide"):
        generer(type="general", du="2026-13-40")
    with pytest.raises(ErreurMetier, match="précéder"):
        generer(type="general", du="2026-02-01", au="2026-01-01")
    with pytest.raises(ErreurMetier, match="Type de rapport inconnu"):
        generer(type="inconnu")


def test_tendance_sur_sept_jours(base):
    r = generer(type="general", au="2026-01-05")
    jours = [t[0] for t in r.tendance]
    assert len(jours) == 7 and jours[-1] == "2026-01-05"
    assert {t[0]: (t[1], t[2]) for t in r.tendance}["2026-01-05"] == (1, 1)


def test_exports_excel_et_pdf(base):
    r = generer(type="general")
    assert r.excel()[:2] == b"PK"
    valeurs = [c.value for ligne in load_workbook(io.BytesIO(r.excel())).active.iter_rows() for c in ligne]
    assert "Matière" in valeurs and "Taux (%)" in valeurs
    assert r.pdf()[:4] == b"%PDF"


def test_rapports_pv_et_particulieres(base):
    assert generer(type="pv").lignes == ()
    assert generer(type="particulieres").lignes == ()

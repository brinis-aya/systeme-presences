"""Export Excel et PDF de la liste des étudiants d'un groupe."""
from datetime import datetime
from io import BytesIO

from openpyxl import load_workbook

from app_enseignant.models.etudiants import Etudiant
from app_enseignant.services.export_etudiants_service import (
    exporter_excel,
    exporter_pdf,
    informations_groupe,
    nom_fichier,
)

MAINTENANT = datetime(2026, 12, 19, 22, 30)
ETUDIANTS = tuple(
    Etudiant(i, f"00115{i:05d}", f"NOM{i}", f"Prénom{i}", "M1", "ISI", "M1 ISI G1")
    for i in range(1, 61)
)


def test_nom_fichier_sans_accents_ni_espaces():
    assert nom_fichier("M1 Réseaux G1", "xlsx") == "etudiants_M1_Reseaux_G1.xlsx"
    assert nom_fichier("///", "pdf") == "etudiants_groupe.pdf"


def test_informations_du_groupe():
    assert informations_groupe(ETUDIANTS) == "Niveau : M1  •  Spécialité : ISI"


def test_excel_contient_tous_les_etudiants():
    feuille = load_workbook(BytesIO(exporter_excel("M1 ISI G1", ETUDIANTS, maintenant=MAINTENANT))).active
    assert feuille["A1"].value == "Liste des étudiants — M1 ISI G1"
    assert "60 étudiant(s)" in feuille["A3"].value and "19/12/2026" in feuille["A3"].value
    assert [c.value for c in feuille[5]] == ["N°", "Matricule", "Nom", "Prénom"]
    assert [c.value for c in feuille[6]] == [1, "0011500001", "NOM1", "Prénom1"]  # zéros de tête conservés
    assert feuille.max_row == 5 + 60


def test_pdf_valide_et_plusieurs_pages():
    pdf = exporter_pdf("M1 ISI G1", ETUDIANTS, maintenant=MAINTENANT)
    assert pdf.startswith(b"%PDF")
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") >= 2  # 60 lignes : plus d'une page


def test_liste_vide_ne_plante_pas():
    assert exporter_excel("Vide", ()) and exporter_pdf("Vide", ())
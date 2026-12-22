"""Export commun Excel / PDF (utilisé par les applications Responsable et Enseignant)."""
from datetime import datetime
from io import BytesIO

from openpyxl import load_workbook

from commun.utils.export import exporter_excel, exporter_pdf, nom_fichier

MAINTENANT = datetime(2026, 12, 19, 22, 30)
ENTETES = ("Matricule", "Nom", "Prénom")
LIGNES = [(f"00115{i:05d}", f"NOM{i}", f"Prénom{i}") for i in range(1, 61)]


def test_nom_fichier_sans_accents_ni_espaces():
    assert nom_fichier("M1 Réseaux G1", "xlsx", "etudiants") == "etudiants_M1_Reseaux_G1.xlsx"
    assert nom_fichier("Bilan", "pdf") == "Bilan.pdf"
    assert nom_fichier("///", "pdf") == "export.pdf"


def test_excel_avec_numerotation():
    contenu = exporter_excel("Liste — M1", ENTETES, LIGNES, infos=["Niveau : M1"], unite="étudiant(s)",
                             numeroter=True, colonnes_centrees=(0,), maintenant=MAINTENANT)
    feuille = load_workbook(BytesIO(contenu)).active
    assert feuille["A1"].value == "Liste — M1" and feuille["A2"].value == "Niveau : M1"
    assert "60 étudiant(s)" in feuille["A3"].value and "19/12/2026" in feuille["A3"].value
    assert [c.value for c in feuille[5]] == ["N°", "Matricule", "Nom", "Prénom"]
    assert [c.value for c in feuille[6]] == [1, "0011500001", "NOM1", "Prénom1"]   # zéros de tête conservés
    assert feuille.max_row == 5 + 60


def test_excel_sans_numerotation():
    feuille = load_workbook(BytesIO(exporter_excel("T", ("A", "B"), [("x", 2)]))).active
    assert [c.value for c in feuille[4]] == ["A", "B"] and [c.value for c in feuille[5]] == ["x", 2]


def test_pdf_valide_et_plusieurs_pages():
    pdf = exporter_pdf("Liste — M1", ENTETES, LIGNES, numeroter=True, maintenant=MAINTENANT)
    assert pdf.startswith(b"%PDF")
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") >= 2


def test_pdf_paysage_et_caracteres_speciaux():
    pdf = exporter_pdf("R&D <test>", ("A", "B", "C", "D"), [("é & <b>", "2", "3", "4")], paysage=True,
                       largeurs_relatives=(3, 1, 1, 1))
    assert pdf.startswith(b"%PDF")


def test_tableau_vide_ne_plante_pas():
    assert exporter_excel("Vide", ENTETES, []) and exporter_pdf("Vide", ENTETES, [])


def test_cellules_sur_plusieurs_lignes_et_total_personnalise():
    lignes = [("08:00\n09:30", "Algo\nCOUR • Salle B2")]
    feuille = load_workbook(BytesIO(exporter_excel("Grille", ("Horaire", "Lundi"), lignes, total=3,
                                                   unite="séance(s)", maintenant=MAINTENANT))).active
    assert "3 séance(s)" in feuille["A2"].value                       # total remplace le nombre de lignes
    assert feuille["A5"].value == "08:00\n09:30" and feuille["B5"].alignment.wrap_text
    pdf = exporter_pdf("Grille", ("Horaire", "Lundi"), lignes, total=3, paysage=True, largeurs_relatives=(1, 2))
    assert pdf.startswith(b"%PDF")
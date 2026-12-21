"""Export de grille horaire (Excel et PDF) : contenu, couleurs, créneaux, grille vide."""
import io

from openpyxl import load_workbook

from commun.utils import export_grille
from commun.utils.export_grille import BlocGrille

JOURS = ["Dimanche", "Lundi", "Mardi"]
CRENEAUX = [("08:00", "09:30"), ("10:00", "11:30")]
CASES = {
    ("Lundi", ("08:00", "09:30")): [BlocGrille("COUR", "Algo", ("Salle B2", "M1 ISI G1"), "#6366F1")],
    ("Mardi", ("10:00", "11:30")): [
        BlocGrille("TD", "Réseaux", ("Salle A1", "M1 ISI G2"), "#F59E0B"),
        BlocGrille("TP", "Systèmes", ("Salle TP3", "M1 ISI G3"), "#10B981"),
    ],
}


def excel():
    donnees = export_grille.exporter_grille_excel("Emploi du temps", JOURS, CRENEAUX, CASES, infos=["2 séance(s)"])
    return load_workbook(io.BytesIO(donnees)).active


def test_excel_entete_et_creneaux():
    ws = excel()
    assert ws["A1"].value == "Emploi du temps"
    assert ws["A2"].value == "2 séance(s)"
    ligne = next(r for r in range(1, 10) if ws.cell(r, 1).value == "Horaire")
    assert [ws.cell(ligne, c).value for c in range(1, 5)] == ["Horaire", *JOURS]
    assert ws.cell(ligne + 1, 1).value == "08:00\n09:30"
    assert ws.cell(ligne + 2, 1).value == "10:00\n11:30"


def test_excel_contenu_des_cases_et_couleur():
    ws = excel()
    ligne = next(r for r in range(1, 10) if ws.cell(r, 1).value == "Horaire")
    lundi_8h = ws.cell(ligne + 1, 3)
    assert "[COUR] Algo" in lundi_8h.value and "Salle B2" in lundi_8h.value and "M1 ISI G1" in lundi_8h.value
    assert lundi_8h.fill.fgColor.rgb.endswith(export_grille._eclaircir("#6366F1"))
    assert ws.cell(ligne + 1, 2).value is None                      # dimanche 8h : case vide
    double = ws.cell(ligne + 2, 4).value                            # deux séances dans la même case
    assert "Réseaux" in double and "Systèmes" in double


def test_excel_mise_en_page():
    ws = excel()
    assert ws.page_setup.orientation == "landscape"
    ligne = next(r for r in range(1, 10) if ws.cell(r, 1).value == "Horaire")
    assert ws.freeze_panes == f"B{ligne + 1}"          # en-tête et colonne des horaires figés


def test_pdf_valide_en_paysage_avec_numerotation():
    donnees = export_grille.exporter_grille_pdf("Emploi du temps", JOURS, CRENEAUX, CASES, infos=["2 séance(s)"])
    assert donnees.startswith(b"%PDF")
    assert b"/MediaBox [ 0 0 841.88" in donnees                    # A4 paysage


def test_pdf_plusieurs_pages_quand_beaucoup_de_creneaux():
    import re
    creneaux = [(f"{h:02d}:00", f"{h:02d}:50") for h in range(6, 24)] + [(f"{h:02d}:10", f"{h:02d}:55") for h in range(6, 24)]
    donnees = export_grille.exporter_grille_pdf("Emploi du temps", JOURS, creneaux, {})
    assert len(re.findall(rb"/Type /Page(?![s])", donnees)) >= 2


def test_grille_vide_ne_plante_pas():
    assert export_grille.exporter_grille_excel("Vide", JOURS, [], {})[:2] == b"PK"
    assert export_grille.exporter_grille_pdf("Vide", JOURS, [], {}).startswith(b"%PDF")


def test_texte_avec_caracteres_speciaux_dans_le_pdf():
    cases = {("Lundi", ("08:00", "09:30")): [BlocGrille("COUR", "Maths <1> & Algèbre", ("Salle B2",), "#6366F1")]}
    assert export_grille.exporter_grille_pdf("É & <T>", JOURS, [("08:00", "09:30")], cases).startswith(b"%PDF")


def test_nom_fichier():
    from datetime import datetime
    assert export_grille.nom_fichier("Emploi du temps", "pdf", datetime(2026, 12, 19)) == "emploi_du_temps_20261219.pdf"

"""Export PDF / Excel (UC04) et lecture des fichiers importés (UC05)."""
import io
import re
import zlib

import pytest
from openpyxl import Workbook, load_workbook

from commun.utils.export import vers_excel, vers_pdf
from commun.utils.import_fichier import FichierIllisible, lire_tableau, normaliser

ENTETES = ["Nom", "Type"]
LIGNES = [["Amphi « A »", "Amphithéâtre"], ["Salle (TP) \\ 2", None]]


def test_excel_relisible():
    feuille = load_workbook(io.BytesIO(vers_excel("Salles", ENTETES, LIGNES))).active
    assert [[c.value for c in r] for r in feuille.iter_rows()] == [ENTETES, ["Amphi « A »", "Amphithéâtre"], ["Salle (TP) \\ 2", None]]
    assert feuille.title == "Salles"


def test_pdf_structure_et_texte():
    pdf = vers_pdf("Salles", ENTETES, LIGNES)
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
    assert b"(Amphi \xab A \xbb)" in pdf and b"(Salle \\(TP\\) \\\\ 2)" in pdf and b"(Amphith\xe9\xe2tre)" in pdf
    # la table xref pointe bien sur chaque objet
    xref = int(re.search(rb"startxref\n(\d+)", pdf).group(1))
    positions = [int(l[:10]) for l in pdf[xref:].split(b"\n")[3:] if re.match(rb"^\d{10} 00000 n", l)]
    assert positions and all(pdf[p:].split(b" ", 1)[0].isdigit() and pdf[p:p + 20].split(b"\n")[0].endswith(b"0 obj") for p in positions)


def test_pdf_plusieurs_pages():
    pdf = vers_pdf("Long", ["A"], [[str(i)] for i in range(100)])
    assert pdf.count(b"/Type /Page ") == 4 and b"(Page 4/4)" in pdf        # 30 lignes par page


def test_normaliser_entetes():
    assert normaliser(" Heure début ") == "heure_debut" and normaliser("Spécialité") == "specialite" and normaliser("Nom-d'agent") == "nom_d_agent"


def test_lire_csv_point_virgule_windows():
    contenu = "Nom;Prénom\r\nBenali;Amine\r\n;\r\nKaci;Éric\r\n".encode("cp1252")
    assert lire_tableau("agents.CSV", contenu) == [{"nom": "Benali", "prenom": "Amine"}, {"nom": "Kaci", "prenom": "Éric"}]


def test_lire_csv_virgule_utf8_bom():
    assert lire_tableau("n.csv", "\ufeffnom,x\nL1,\nM2,y\n".encode("utf-8")) == [{"nom": "L1", "x": ""}, {"nom": "M2", "x": "y"}]


def test_lire_excel():
    from datetime import time
    wb = Workbook()
    wb.active.append(["Jour", "Heure début", "Matricule"])
    wb.active.append(["Lundi", time(8, 0), 1234.0])
    tampon = io.BytesIO()
    wb.save(tampon)
    assert lire_tableau("edt.xlsx", tampon.getvalue()) == [{"jour": "Lundi", "heure_debut": "08:00", "matricule": "1234"}]


@pytest.mark.parametrize("nom,contenu", [("a.xlsx", b"pas un zip"), ("a.txt", b"x"), ("a.csv", b""), ("a.csv", b"\n\n")])
def test_fichier_illisible(nom, contenu):
    with pytest.raises(FichierIllisible):
        lire_tableau(nom, contenu)

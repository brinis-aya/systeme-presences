"""Export des données affichées (UC04) en Excel (.xlsx, openpyxl) et en PDF (générateur intégré, sans dépendance).

Les deux fonctions prennent un titre, les en-têtes et les lignes (valeurs quelconques, converties en texte)
et retournent le contenu du fichier en octets : la vue n'a plus qu'à le proposer au téléchargement.
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Sequence

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def _texte(v) -> str:
    return "" if v is None else str(v)


def vers_excel(titre: str, entetes: Sequence[str], lignes: Sequence[Sequence]) -> bytes:
    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "".join(c for c in titre if c not in '[]:*?/\\')[:31] or "Export"
    feuille.append(list(entetes))
    for cellule in feuille[1]:
        cellule.font = Font(bold=True, color="FFFFFF")
        cellule.fill = PatternFill("solid", fgColor="6366F1")
    for ligne in lignes:
        feuille.append([_texte(v) for v in ligne])
    for i, entete in enumerate(entetes, start=1):
        largeur = max([len(_texte(entete))] + [len(_texte(l[i - 1])) for l in lignes])
        feuille.column_dimensions[get_column_letter(i)].width = min(max(largeur + 2, 8), 60)
    feuille.freeze_panes = "A2"
    tampon = io.BytesIO()
    classeur.save(tampon)
    return tampon.getvalue()


# ---------- PDF -----------------------------------------------------------------------------------
LARGEUR, HAUTEUR, MARGE = 842, 595, 36          # A4 paysage, en points
TAILLE, HAUTEUR_LIGNE = 8.5, 15


def _pdf_chaine(texte: str) -> bytes:
    octets = texte.encode("cp1252", errors="replace")       # WinAnsiEncoding : accents français, « », ’, …
    return b"(" + octets.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def _ajuster(texte: str, largeur_pt: float) -> str:
    # shortcut: largeur moyenne d'un caractère Helvetica estimée (0,55 × taille), un texte très large peut déborder un peu
    max_car = max(int(largeur_pt / (TAILLE * 0.55)), 1)
    texte = " ".join(texte.split())
    return texte if len(texte) <= max_car else texte[: max_car - 1] + "…"


def vers_pdf(titre: str, entetes: Sequence[str], lignes: Sequence[Sequence]) -> bytes:
    lignes = [[_texte(v) for v in l] for l in lignes]
    utile = LARGEUR - 2 * MARGE
    poids = [min(max([len(e)] + [len(l[i]) for l in lignes]), 40) + 2 for i, e in enumerate(entetes)]
    largeurs = [utile * p / sum(poids) for p in poids]
    par_page = int((HAUTEUR - 2 * MARGE - 60) // HAUTEUR_LIGNE)
    pages = [lignes[i:i + par_page] for i in range(0, len(lignes), par_page)] or [[]]
    date = datetime.now().strftime("%d/%m/%Y %H:%M")

    def texte(x, y, chaine, police=b"F1", taille=TAILLE) -> bytes:
        return b"BT /%s %.1f Tf %.1f %.1f Td %s Tj ET\n" % (police, taille, x, y, _pdf_chaine(chaine))

    flux = []
    for n, bloc in enumerate(pages, start=1):
        c = [texte(MARGE, HAUTEUR - MARGE - 10, titre, b"F2", 14),
             texte(MARGE, HAUTEUR - MARGE - 26, f"Exporté le {date} — {len(lignes)} ligne(s)", taille=8),
             texte(LARGEUR - MARGE - 50, MARGE - 14, f"Page {n}/{len(pages)}", taille=8)]
        y = HAUTEUR - MARGE - 52
        c.append(b"0.39 0.40 0.95 rg %.1f %.1f %.1f %d re f 0 g\n" % (MARGE, y - 4, utile, HAUTEUR_LIGNE))
        for i, (rangee, police) in enumerate([(list(entetes), b"F2")] + [(l, b"F1") for l in bloc]):
            if i == 0:
                c.append(b"1 g\n")
            elif i % 2 == 0:
                c.append(b"0.95 0.96 0.98 rg %.1f %.1f %.1f %d re f 0 g\n" % (MARGE, y - 4, utile, HAUTEUR_LIGNE))
            x = MARGE
            for valeur, larg in zip(rangee, largeurs):
                c.append(texte(x + 3, y, _ajuster(valeur, larg - 6), police))
                x += larg
            if i == 0:
                c.append(b"0 g\n")
            y -= HAUTEUR_LIGNE
        flux.append(b"".join(c))

    # objets : 1 catalogue, 2 pages, 3-4 polices, puis (page, contenu) par page
    objets = [None, None,
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
              b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for contenu in flux:
        num_page = len(objets) + 1
        kids.append(b"%d 0 R" % num_page)
        objets.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                      b"/Contents %d 0 R >>" % (LARGEUR, HAUTEUR, num_page + 1))
        objets.append(b"<< /Length %d >>\nstream\n" % len(contenu) + contenu + b"\nendstream")
    objets[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objets[1] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % len(kids)

    sortie = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    positions = []
    for i, obj in enumerate(objets, start=1):
        positions.append(len(sortie))
        sortie += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
    debut_xref = len(sortie)
    sortie += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objets) + 1)
    sortie += b"".join(b"%010d 00000 n \n" % p for p in positions)
    sortie += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objets) + 1, debut_xref)
    return bytes(sortie)

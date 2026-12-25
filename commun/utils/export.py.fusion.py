"""Export de tableaux en Excel (.xlsx) et en PDF, commun aux applications Responsable et Enseignant.

Module sans interface ni accès aux données : on lui donne un titre, des en-têtes et des lignes,
il renvoie le contenu du fichier sous forme d'octets. L'enregistrement chez l'utilisateur est
géré par commun/utils/enregistrement.py.

Exemple :
    contenu = exporter_pdf("Liste des étudiants — M1 ISI", ["Matricule", "Nom"], lignes,
                           infos=["Niveau : M1"], numeroter=True, unite="étudiant(s)")
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from io import BytesIO
from typing import Sequence

COULEUR_PRIMAIRE = "6366F1"
COULEUR_PALE = "EEF2FF"
COULEUR_BORDURE = "E2E8F0"
COULEUR_TEXTE = "1E293B"
COULEUR_TEXTE_DOUX = "64748B"
NOM_SYSTEME = "Système de Présence"
TITRE_NUMERO = "N°"

Ligne = Sequence[object]


def nom_fichier(base: str, extension: str, prefixe: str = "") -> str:
    """Nom de fichier sûr : sans accents ni espaces, ex. « etudiants_M1_ISI_G1.xlsx »."""
    sans_accents = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    propre = re.sub(r"[^A-Za-z0-9]+", "_", sans_accents).strip("_") or "export"
    return f"{prefixe}_{propre}.{extension}" if prefixe else f"{propre}.{extension}"


def _date(maintenant: datetime | None) -> str:
    return (maintenant or datetime.now()).strftime("%d/%m/%Y à %H:%M")


def _resume(nb: int, unite: str, maintenant: datetime | None) -> str:
    return f"{nb} {unite} — exporté le {_date(maintenant)}"


def _hauteur_ligne(valeurs, largeurs) -> float:
    """Hauteur Excel (en points) d'une ligne dont certaines cellules contiennent des retours à la ligne."""
    from math import ceil

    nb = 1
    for valeur, largeur in zip(valeurs, largeurs):
        if isinstance(valeur, str):
            total = sum(max(1, ceil(len(partie) / max(1.0, largeur * 0.95))) for partie in valeur.split("\n"))
            nb = max(nb, total)
    return 0 if nb == 1 else 15 * nb + 6


def _preparer(entetes: Sequence[str], lignes: Sequence[Ligne], numeroter: bool):
    """Ajoute la colonne N° si demandé ; retourne (entetes, lignes, décalage des colonnes)."""
    if not numeroter:
        return list(entetes), [list(ligne) for ligne in lignes], 0
    return (
        [TITRE_NUMERO, *entetes],
        [[n, *ligne] for n, ligne in enumerate(lignes, start=1)],
        1,
    )


# ---------------------------------------------------------------- Excel --
def exporter_excel(
    titre: str,
    entetes: Sequence[str],
    lignes: Sequence[Ligne],
    *,
    infos: Sequence[str] = (),
    unite: str = "ligne(s)",
    nom_feuille: str = "Données",
    largeurs: Sequence[int] | None = None,
    colonnes_centrees: Sequence[int] = (),
    numeroter: bool = False,
    total: int | None = None,
    maintenant: datetime | None = None,
) -> bytes:
    """Les cellules peuvent contenir des retours à la ligne (« \\n »).
    `total` remplace le nombre affiché dans la ligne de résumé (par défaut : nombre de lignes).
    `colonnes_centrees` et `largeurs` désignent les colonnes de `entetes` (0 = la première, hors N°).
    Les valeurs texte restent du texte (zéros de tête des matricules conservés)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    entetes_f, lignes_f, decalage = _preparer(entetes, lignes, numeroter)
    centrees = {c + decalage for c in colonnes_centrees} | ({0} if numeroter else set())

    classeur = Workbook()
    feuille = classeur.active
    feuille.title = nom_feuille[:31]

    fin = Side(style="thin", color=COULEUR_BORDURE)
    bordure = Border(left=fin, right=fin, top=fin, bottom=fin)

    feuille["A1"] = titre
    feuille["A1"].font = Font(size=15, bold=True, color=COULEUR_PRIMAIRE)
    ligne_courante = 2
    for texte in (*infos, _resume(len(lignes_f) if total is None else total, unite, maintenant)):
        feuille.cell(row=ligne_courante, column=1, value=texte).font = Font(size=11, color=COULEUR_TEXTE_DOUX)
        ligne_courante += 1

    ligne_entete = ligne_courante + 1
    for col, texte in enumerate(entetes_f):
        cellule = feuille.cell(row=ligne_entete, column=col + 1, value=texte)
        cellule.font = Font(bold=True, color="FFFFFF")
        cellule.fill = PatternFill("solid", start_color=COULEUR_PRIMAIRE)
        cellule.alignment = Alignment(horizontal="center", vertical="center")
        cellule.border = bordure

    largeurs_finales = []
    for col in range(len(entetes_f)):
        if numeroter and col == 0:
            largeurs_finales.append(7)
        else:
            source = col - decalage
            largeurs_finales.append(largeurs[source] if largeurs and source < len(largeurs) else 22)

    for i, ligne in enumerate(lignes_f, start=1):
        for col, valeur in enumerate(ligne):
            cellule = feuille.cell(row=ligne_entete + i, column=col + 1, value=valeur)
            cellule.border = bordure
            cellule.font = Font(color=COULEUR_TEXTE)
            cellule.alignment = Alignment(
                horizontal="center" if col in centrees else None, vertical="center", wrap_text=True
            )
            if isinstance(valeur, str):
                cellule.number_format = "@"
            if i % 2 == 0:
                cellule.fill = PatternFill("solid", start_color=COULEUR_PALE)
        hauteur = _hauteur_ligne(ligne, largeurs_finales)
        if hauteur:
            feuille.row_dimensions[ligne_entete + i].height = hauteur

    for col, largeur in enumerate(largeurs_finales):
        feuille.column_dimensions[get_column_letter(col + 1)].width = largeur
    feuille.freeze_panes = feuille.cell(row=ligne_entete + 1, column=1)

    sortie = BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()


# ------------------------------------------------------------------ PDF --
def exporter_pdf(
    titre: str,
    entetes: Sequence[str],
    lignes: Sequence[Ligne],
    *,
    infos: Sequence[str] = (),
    unite: str = "ligne(s)",
    largeurs_relatives: Sequence[float] | None = None,
    colonnes_centrees: Sequence[int] = (),
    numeroter: bool = False,
    paysage: bool = False,
    pied_de_page: str = NOM_SYSTEME,
    total: int | None = None,
    maintenant: datetime | None = None,
) -> bytes:
    """Les cellules peuvent contenir des retours à la ligne (« \\n »).
    `total` remplace le nombre affiché dans la ligne de résumé (par défaut : nombre de lignes).
    `largeurs_relatives` : poids de chaque colonne de `entetes` (hors N°), ajustés à la largeur de page."""
    from xml.sax.saxutils import escape

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    entetes_f, lignes_f, decalage = _preparer(entetes, lignes, numeroter)
    centrees = {c + decalage for c in colonnes_centrees} | ({0} if numeroter else set())

    taille = landscape(A4) if paysage else A4
    largeur_utile = taille[0] - 4 * cm
    poids = list(largeurs_relatives) if largeurs_relatives and len(largeurs_relatives) == len(entetes) \
        else [1.0] * len(entetes)
    largeur_numero = 1.3 * cm if numeroter else 0
    somme_poids = sum(poids)
    col_widths = [(largeur_utile - largeur_numero) * p / somme_poids for p in poids]
    if numeroter:
        col_widths = [largeur_numero, *col_widths]

    primaire = colors.HexColor("#" + COULEUR_PRIMAIRE)
    pale = colors.HexColor("#" + COULEUR_PALE)
    bordure = colors.HexColor("#" + COULEUR_BORDURE)
    doux = colors.HexColor("#" + COULEUR_TEXTE_DOUX)

    style_titre = ParagraphStyle("titre", fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=primaire)
    style_info = ParagraphStyle("info", fontName="Helvetica", fontSize=10, leading=14, textColor=doux)
    style_cellule = ParagraphStyle("cellule", fontName="Helvetica", fontSize=9.5, leading=12,
                                   textColor=colors.HexColor("#" + COULEUR_TEXTE))

    style_centre = ParagraphStyle("centre", parent=style_cellule, alignment=TA_CENTER)

    def cellule(valeur, col):
        texte = escape(str(valeur)).replace("\n", "<br/>")
        return Paragraph(texte, style_centre if col in centrees else style_cellule)

    def pied(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8.5)
        canvas.setFillColor(doux)
        canvas.drawString(2 * cm, 1.2 * cm, f"{pied_de_page} — {titre}"[:110])
        canvas.drawRightString(taille[0] - 2 * cm, 1.2 * cm, f"Page {document.page}")
        canvas.restoreState()

    contenu = [Paragraph(escape(titre), style_titre)]
    contenu += [Paragraph(escape(t), style_info) for t in (*infos, _resume(len(lignes_f) if total is None else total, unite, maintenant))]
    contenu.append(Spacer(1, 0.5 * cm))

    donnees = [list(entetes_f)] + [
        [cellule(v, c) for c, v in enumerate(ligne)]
        for ligne in lignes_f
    ]
    tableau = Table(donnees, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), primaire),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#" + COULEUR_TEXTE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, bordure),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, pale]),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
    ]
    tableau.setStyle(TableStyle(style))
    contenu.append(tableau)

    sortie = BytesIO()
    SimpleDocTemplate(
        sortie, pagesize=taille, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title=titre, author=NOM_SYSTEME,
    ).build(contenu, onFirstPage=pied, onLaterPages=pied)
    return sortie.getvalue()


# Constantes du g?n?rateur PDF Admin
LARGEUR, HAUTEUR, MARGE = 842, 595, 36
TAILLE, HAUTEUR_LIGNE = 8.5, 15

# ===== Fonctions d'export de l'application Admin =====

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

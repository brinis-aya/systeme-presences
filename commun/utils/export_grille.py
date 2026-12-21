"""Export d'une grille horaire (jours en colonnes, créneaux en lignes) en Excel ou en PDF.

Module commun aux deux applications : il ne lit pas la base et n'affiche rien à l'écran.
On lui donne les colonnes (jours), les créneaux (début, fin) et, pour chaque case,
la liste des blocs à y afficher.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping, Sequence
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INDIGO = "#6366F1"
INDIGO_PALE = "#EEF2FF"
TEXTE = "#1E293B"
TEXTE_DOUX = "#64748B"
BORDURE = "#CBD5E1"

Creneau = tuple[str, str]
Cases = Mapping[tuple[str, Creneau], Sequence["BlocGrille"]]


@dataclass(frozen=True)
class BlocGrille:
    """Contenu d'une séance dans une case : une étiquette (type), un titre et des détails."""
    etiquette: str
    titre: str
    details: tuple[str, ...] = ()
    couleur: str = INDIGO


def _sans_diese(couleur: str) -> str:
    return couleur.lstrip("#").upper()


def _eclaircir(couleur: str, part: float = 0.82) -> str:
    """Mélange la couleur avec du blanc (fond de case lisible, y compris à l'impression)."""
    c = _sans_diese(couleur)
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "%02X%02X%02X" % tuple(round(v + (255 - v) * part) for v in (r, g, b))


def date_export(maintenant: datetime | None = None) -> str:
    return (maintenant or datetime.now()).strftime("%d/%m/%Y %H:%M")


def nom_fichier(base: str, extension: str, maintenant: datetime | None = None) -> str:
    """Ex. : emploi_du_temps_20261219.xlsx (accents et espaces retirés)."""
    propre = "".join(c if c.isalnum() else "_" for c in base.lower()).strip("_") or "export"
    return f"{propre}_{(maintenant or datetime.now()).strftime('%Y%m%d')}.{extension}"


# ---------------------------------------------------------------- Excel ----
def exporter_grille_excel(
    titre: str,
    colonnes: Sequence[str],
    creneaux: Sequence[Creneau],
    cases: Cases,
    *,
    infos: Sequence[str] = (),
    libelle_horaire: str = "Horaire",
    nom_feuille: str = "Emploi du temps",
) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = nom_feuille[:31]
    n_cols = len(colonnes) + 1
    fine = Side(style="thin", color=_sans_diese(BORDURE))
    bordure = Border(left=fine, right=fine, top=fine, bottom=fine)

    ligne = 1
    ws.merge_cells(start_row=ligne, start_column=1, end_row=ligne, end_column=n_cols)
    c = ws.cell(row=ligne, column=1, value=titre)
    c.font = Font(name="Calibri", size=16, bold=True, color=_sans_diese(INDIGO))
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[ligne].height = 26
    ligne += 1
    for texte in (*infos, f"Exporté le {date_export()}"):
        ws.merge_cells(start_row=ligne, start_column=1, end_row=ligne, end_column=n_cols)
        c = ws.cell(row=ligne, column=1, value=texte)
        c.font = Font(name="Calibri", size=10, color=_sans_diese(TEXTE_DOUX))
        ligne += 1
    ligne += 1

    entete = ligne
    for i, libelle in enumerate([libelle_horaire, *colonnes], start=1):
        c = ws.cell(row=entete, column=i, value=libelle)
        c.font = Font(name="Calibri", bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=_sans_diese(INDIGO))
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = bordure
    ws.row_dimensions[entete].height = 24

    for debut, fin in creneaux:
        ligne += 1
        h = ws.cell(row=ligne, column=1, value=f"{debut}\n{fin}")
        h.font = Font(name="Calibri", bold=True, color=_sans_diese(TEXTE))
        h.fill = PatternFill("solid", fgColor=_sans_diese(INDIGO_PALE))
        h.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        h.border = bordure
        nb_lignes = 2
        for j, jour in enumerate(colonnes, start=2):
            blocs = list(cases.get((jour, (debut, fin)), ()))
            c = ws.cell(row=ligne, column=j)
            c.border = bordure
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if blocs:
                parties = ["\n".join([f"[{b.etiquette}] {b.titre}", *b.details]) for b in blocs]
                c.value = "\n\n".join(parties)
                c.font = Font(name="Calibri", size=10, color=_sans_diese(TEXTE))
                c.fill = PatternFill("solid", fgColor=_eclaircir(blocs[0].couleur))
                nb_lignes = max(nb_lignes, sum(1 + len(b.details) for b in blocs) + (len(blocs) - 1))
        ws.row_dimensions[ligne].height = max(44, 15 * nb_lignes)

    ws.column_dimensions["A"].width = 12
    for j in range(2, n_cols + 1):
        ws.column_dimensions[get_column_letter(j)].width = 24
    ws.freeze_panes = ws.cell(row=entete + 1, column=2)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{entete}:{entete}"

    sortie = io.BytesIO()
    wb.save(sortie)
    return sortie.getvalue()


# ------------------------------------------------------------------ PDF ----
class _CanvasNumerote(Canvas):
    """Ajoute « Page X / N » en bas de chaque page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pages: list[dict] = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages)
        for etat in self._pages:
            self.__dict__.update(etat)
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor(TEXTE_DOUX))
            largeur, _ = self._pagesize
            self.drawRightString(largeur - 12 * mm, 8 * mm, f"Page {self._pageNumber} / {total}")
            super().showPage()
        super().save()


def exporter_grille_pdf(
    titre: str,
    colonnes: Sequence[str],
    creneaux: Sequence[Creneau],
    cases: Cases,
    *,
    infos: Sequence[str] = (),
    libelle_horaire: str = "Horaire",
) -> bytes:
    sortie = io.BytesIO()
    doc = SimpleDocTemplate(
        sortie, pagesize=landscape(A4), title=titre,
        leftMargin=10 * mm, rightMargin=10 * mm, topMargin=12 * mm, bottomMargin=14 * mm,
    )
    s_titre = ParagraphStyle("titre", fontName="Helvetica-Bold", fontSize=16, leading=20,
                             textColor=colors.HexColor(INDIGO))
    s_info = ParagraphStyle("info", fontName="Helvetica", fontSize=9, leading=12,
                            textColor=colors.HexColor(TEXTE_DOUX))
    s_entete = ParagraphStyle("entete", fontName="Helvetica-Bold", fontSize=9.5, leading=12,
                              alignment=TA_CENTER, textColor=colors.white)
    s_horaire = ParagraphStyle("horaire", fontName="Helvetica-Bold", fontSize=9, leading=11,
                               alignment=TA_CENTER, textColor=colors.HexColor(TEXTE))
    s_case = ParagraphStyle("case", fontName="Helvetica", fontSize=7.5, leading=9.5,
                            alignment=TA_CENTER, textColor=colors.HexColor(TEXTE))

    histoire = [Paragraph(escape(titre), s_titre)]
    for texte in (*infos, f"Exporté le {date_export()}"):
        histoire.append(Paragraph(escape(texte), s_info))
    histoire.append(Spacer(1, 5 * mm))

    donnees = [[Paragraph(escape(libelle_horaire), s_entete),
                *[Paragraph(escape(j), s_entete) for j in colonnes]]]
    fonds: list[tuple[int, int, str]] = []
    for i, (debut, fin) in enumerate(creneaux, start=1):
        ligne = [Paragraph(f"{escape(debut)}<br/>{escape(fin)}", s_horaire)]
        for j, jour in enumerate(colonnes, start=1):
            blocs = list(cases.get((jour, (debut, fin)), ()))
            morceaux = []
            for b in blocs:
                haut = f"<b><font color='{b.couleur}'>{escape(b.etiquette)}</font></b><br/><b>{escape(b.titre)}</b>"
                bas = "".join(f"<br/>{escape(d)}" for d in b.details)
                morceaux.append(haut + bas)
            ligne.append(Paragraph("<br/><br/>".join(morceaux), s_case) if morceaux else "")
            if blocs:
                fonds.append((j, i, "#" + _eclaircir(blocs[0].couleur)))
        donnees.append(ligne)

    utile = landscape(A4)[0] - 20 * mm
    larg_h = 24 * mm
    larg_j = (utile - larg_h) / max(1, len(colonnes))
    table = Table(donnees, colWidths=[larg_h, *[larg_j] * len(colonnes)], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(INDIGO)),
        ("BACKGROUND", (0, 1), (0, -1), colors.HexColor(INDIGO_PALE)),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor(BORDURE)),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (0, 0), [colors.HexColor(INDIGO)]),
    ]
    style += [("BACKGROUND", (j, i), (j, i), colors.HexColor(f)) for j, i, f in fonds]
    table.setStyle(TableStyle(style))
    histoire.append(table)
    doc.build(histoire, canvasmaker=_CanvasNumerote)
    return sortie.getvalue()

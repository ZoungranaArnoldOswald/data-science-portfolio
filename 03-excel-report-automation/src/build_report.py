"""Build the monthly sales report workbook from the depot exports.

    python src/build_report.py                 # latest month found in input/
    python src/build_report.py --month 2025-02

Output: output/Rapport_ventes_<month>.xlsx with live Excel formulas, so the
workbook stays correct if someone edits a target or a row by hand.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import cleaning  # noqa: E402

FONT = "Arial"
NAVY, BLUE_INPUT, GREY_TXT, LIGHT = "0E3D7E", "0000FF", "666666", "F2F4F7"
XOF = '#,##0" XOF";-#,##0" XOF";"-"'
NUM = '#,##0;-#,##0;"-"'
PCT = '0.0%;-0.0%;"-"'
MONTH_FMT = "mmmm yyyy"
MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
           "novembre", "décembre"]

thin = Side(style="thin", color="D0D5DD")
F = lambda **k: Font(name=FONT, **k)  # noqa: E731


def header(ws, row: int, col: int, labels: list[str]) -> None:
    for i, lab in enumerate(labels):
        c = ws.cell(row, col + i, lab)
        c.font = F(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def body(c, fmt: str | None = None, bold=False, color=None) -> None:
    c.font = F(size=10, bold=bold, color=color)
    if fmt:
        c.number_format = fmt
    c.border = Border(bottom=thin)


def widths(ws, w: dict[str, float]) -> None:
    for k, v in w.items():
        ws.column_dimensions[k].width = v


def first_of_month(m: str) -> date:
    y, mo = map(int, m.split("-"))
    return date(y, mo, 1)


# ------------------------------------------------------------------ sheets
def sheet_data(wb, df: pd.DataFrame) -> int:
    ws = wb.create_sheet("Données")
    cols = ["Date", "Mois", "Dépôt", "Client", "Canal", "Produit", "Catégorie", "Quantité", "Prix unitaire",
            "Montant", "Fichier source", "Ligne source"]
    ws.append(cols)
    for r in df.itertuples(index=False):
        ws.append([r.date, first_of_month(r.mois), r.depot, r.client, r.canal, r.produit, r.categorie, r.quantite,
                   r.prix_unitaire, None, r.fichier, r.ligne])
    n = len(df) + 1
    for i in range(2, n + 1):
        ws.cell(i, 10, f"=H{i}*I{i}")
        ws.cell(i, 1).number_format = "dd/mm/yyyy"
        ws.cell(i, 2).number_format = "mmm yyyy"
        for j in (8, 9, 10):
            ws.cell(i, j).number_format = NUM
    for row in ws.iter_rows(min_row=1, max_row=n):
        for c in row:
            c.font = F(size=9, bold=c.row == 1)
    tab = Table(displayName="Donnees", ref=f"A1:L{n}")
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(tab)
    ws.freeze_panes = "A2"
    widths(ws, dict(A=11, B=10, C=7, D=11, E=12, F=27, G=11, H=9, I=12, J=13, K=30, L=8))
    return n


def sheet_targets(wb, targets: pd.DataFrame) -> int:
    ws = wb.create_sheet("Objectifs")
    ws.append(["Dépôt", "Mois", "Objectif CA (XOF)"])
    for r in targets.itertuples(index=False):
        ws.append([r.depot, first_of_month(r.mois), r.objectif_ca])
    n = len(targets) + 1
    header(ws, 1, 1, ["Dépôt", "Mois", "Objectif CA (XOF)"])
    for i in range(2, n + 1):
        body(ws.cell(i, 1))
        body(ws.cell(i, 2), "mmm yyyy")
        body(ws.cell(i, 3), XOF, color=BLUE_INPUT)
    ws["E1"] = "Les cellules en bleu sont des saisies : modifiez un objectif, tout le rapport se recalcule."
    ws["E1"].font = F(size=9, italic=True, color=GREY_TXT)
    widths(ws, dict(A=9, B=12, C=20))
    return n


def sheet_quality(wb, log: pd.DataFrame, n_files: int) -> None:
    ws = wb.create_sheet("Contrôle qualité")
    ws["A1"] = "Contrôle qualité des fichiers reçus"
    ws["A1"].font = F(size=14, bold=True)
    ws["A2"] = (f"{n_files} fichiers lus. Chaque correction automatique est tracée ci-dessous : "
                "rien n'est modifié ni supprimé sans laisser de trace.")
    ws["A2"].font = F(size=9, color=GREY_TXT)
    header(ws, 4, 1, ["Contrôle", "Nombre", "Action"])
    kinds = [("Doublon", "Ligne supprimée"), ("Produit inconnu", "Ligne rejetée"),
             ("Nom de produit corrigé", "Rapproché du catalogue"), ("Prix manquant", "Prix catalogue appliqué"),
             ("Retour client", "Quantité négative"), ("Quantité inhabituelle", "Conservée - à vérifier"),
             ("Date illisible", "Ligne rejetée"), ("Quantité illisible", "Ligne rejetée"),
             ("Fichier absent", "Dépôt manquant")]
    start = 12 + len(kinds)
    end = start + max(len(log), 1)
    for i, (k, a) in enumerate(kinds):
        r = 5 + i
        body(ws.cell(r, 1, k))
        body(ws.cell(r, 2, f'=COUNTIF($D${start + 1}:$D${end},A{r})'), NUM, bold=True)
        body(ws.cell(r, 3, a), color=GREY_TXT)
    ws.cell(start - 1, 1, "Journal détaillé").font = F(size=12, bold=True)
    header(ws, start, 1, ["Fichier", "Ligne", "Dépôt", "Contrôle", "Valeur d'origine", "Action"])
    for i, r in enumerate(log.itertuples(index=False)):
        vals = [r.fichier, r.ligne, r.depot, r.controle, r.valeur_origine, r.action]
        for j, v in enumerate(vals):
            body(ws.cell(start + 1 + i, j + 1, None if pd.isna(v) else v))
    ws.freeze_panes = ws.cell(start + 1, 1)
    widths(ws, dict(A=30, B=9, C=24, D=24, E=30, F=46))


def sheet_products(wb, products: list[str], n_data: int) -> None:
    ws = wb.create_sheet("Par produit")
    ws["A1"] = "Ventes par produit"
    ws["A1"].font = F(size=14, bold=True)
    ws["A2"] = "=\"Mois : \"&LOWER(TEXT(Synthèse!$C$3,\"mmmm yyyy\"))"
    ws["A2"] = "Mois du rapport : voir l'onglet Synthèse (cellule C3)"
    ws["A2"].font = F(size=9, color=GREY_TXT)
    header(ws, 4, 1, ["Produit", "Catégorie", "Quantité", "CA (XOF)", "Part du CA", "Rang"])
    d = f"Données!$%s$2:$%s${n_data}"
    first, last = 5, 4 + len(products)
    for i, p in enumerate(products):
        r = first + i
        body(ws.cell(r, 1, p))
        body(ws.cell(r, 2, f'=INDEX({d % ("G", "G")},MATCH(A{r},{d % ("F", "F")},0))'))
        body(ws.cell(r, 3, f'=SUMIFS({d % ("H", "H")},{d % ("F", "F")},A{r},{d % ("B", "B")},Synthèse!$C$3)'), NUM)
        body(ws.cell(r, 4, f'=SUMIFS({d % ("J", "J")},{d % ("F", "F")},A{r},{d % ("B", "B")},Synthèse!$C$3)'), XOF)
        body(ws.cell(r, 5, f"=IFERROR(D{r}/$D${last + 1},0)"), PCT)
        body(ws.cell(r, 6, f"=RANK(D{r},$D${first}:$D${last})"), "0")
    t = last + 1
    body(ws.cell(t, 1, "Total"), bold=True)
    body(ws.cell(t, 3, f"=SUM(C{first}:C{last})"), NUM, bold=True)
    body(ws.cell(t, 4, f"=SUM(D{first}:D{last})"), XOF, bold=True)
    body(ws.cell(t, 5, f"=SUM(E{first}:E{last})"), PCT, bold=True)
    ws.conditional_formatting.add(f"D{first}:D{last}", DataBarRule(start_type="num", start_value=0, end_type="max",
                                                                   color="84B9F3"))
    ws.freeze_panes = "A5"
    widths(ws, dict(A=30, B=12, C=11, D=18, E=11, F=7))


def sheet_summary(wb, month: str, depots: pd.DataFrame, months: list[str], n_data: int, n_tgt: int,
                  n_files: int) -> None:
    ws = wb.create_sheet("Synthèse", 0)
    d = f"Données!$%s$2:$%s${n_data}"
    o = f"Objectifs!$%s$2:$%s${n_tgt}"
    m = first_of_month(month)
    ws["A1"] = f"Rapport mensuel des ventes - {MOIS_FR[m.month - 1]} {m.year}"
    ws["A1"].font = F(size=16, bold=True, color=NAVY)
    ws["A2"] = (f"Généré automatiquement le {datetime.now():%d/%m/%Y à %H:%M} à partir de {n_files} fichiers "
                f"de dépôts. Données de démonstration (synthétiques).")
    ws["A2"].font = F(size=9, color=GREY_TXT)
    ws["A3"], ws["C3"] = "Mois du rapport", m
    ws["A3"].font = F(size=10, bold=True)
    ws["C3"].font = F(size=10, bold=True, color=BLUE_INPUT)
    ws["C3"].number_format = MONTH_FMT
    ws["C3"].comment = Comment("Saisie : changez le mois (1er jour du mois) pour recalculer tout le rapport.", "Rapport")
    ws["E3"], ws["G3"] = "Mois précédent", "=EDATE(C3,-1)"
    ws["G3"].number_format = MONTH_FMT
    ws["E3"].font = ws["G3"].font = F(size=10, color=GREY_TXT)

    # KPI tiles: label on row 5, value on row 6, comment on row 7
    tiles = [
        ("Chiffre d'affaires", f"=SUMIFS({d % ('J', 'J')},{d % ('B', 'B')},$C$3)", XOF),
        ("vs mois précédent", f"=IFERROR(A6/SUMIFS({d % ('J', 'J')},{d % ('B', 'B')},$G$3)-1,0)", PCT),
        ("Objectif du mois", f"=SUMIFS({o % ('C', 'C')},{o % ('B', 'B')},$C$3)", XOF),
        ("Taux de réalisation", "=IFERROR(A6/E6,0)", PCT),
        ("Transactions", f"=COUNTIFS({d % ('B', 'B')},$C$3)", NUM),
        ("Panier moyen", "=IFERROR(A6/I6,0)", XOF),
        ("Taux de retours", f"=IFERROR(-SUMIFS({d % ('J', 'J')},{d % ('B', 'B')},$C$3,{d % ('J', 'J')},\"<0\")"
                            f"/SUMIFS({d % ('J', 'J')},{d % ('B', 'B')},$C$3,{d % ('J', 'J')},\">0\"),0)", PCT),
    ]
    for i, (lab, f, fmt) in enumerate(tiles):
        col = 1 + 2 * i
        ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + 1)
        ws.merge_cells(start_row=6, start_column=col, end_row=6, end_column=col + 1)
        a, v = ws.cell(5, col, lab), ws.cell(6, col, f)
        a.font = F(size=9, color=GREY_TXT)
        v.font = F(size=13, bold=True, color=NAVY)
        v.number_format = fmt
        for r in (5, 6):
            for cc in (col, col + 1):
                ws.cell(r, cc).fill = PatternFill("solid", fgColor=LIGHT)
                ws.cell(r, cc).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[6].height = 26

    # Depot table
    top = 9
    ws.cell(top - 1, 1, "Performance par dépôt").font = F(size=12, bold=True)
    cols = ["Dépôt", "Nom", "Région", "CA du mois", "CA mois précédent", "Variation", "Objectif", "Réalisation",
            "Transactions", "Panier moyen", "Part du CA"]
    header(ws, top, 1, cols)
    ws.row_dimensions[top].height = 30
    first, last = top + 1, top + len(depots)
    for i, r in enumerate(depots.itertuples(index=False)):
        x = first + i
        body(ws.cell(x, 1, r.depot), bold=True)
        body(ws.cell(x, 2, r.nom_depot))
        body(ws.cell(x, 3, r.region), color=GREY_TXT)
        body(ws.cell(x, 4, f"=SUMIFS({d % ('J', 'J')},{d % ('C', 'C')},A{x},{d % ('B', 'B')},$C$3)"), XOF)
        body(ws.cell(x, 5, f"=SUMIFS({d % ('J', 'J')},{d % ('C', 'C')},A{x},{d % ('B', 'B')},$G$3)"), XOF)
        body(ws.cell(x, 6, f"=IFERROR(D{x}/E{x}-1,0)"), PCT)
        body(ws.cell(x, 7, f"=SUMIFS({o % ('C', 'C')},{o % ('A', 'A')},A{x},{o % ('B', 'B')},$C$3)"), XOF)
        body(ws.cell(x, 8, f"=IFERROR(D{x}/G{x},0)"), PCT, bold=True)
        body(ws.cell(x, 9, f"=COUNTIFS({d % ('C', 'C')},A{x},{d % ('B', 'B')},$C$3)"), NUM)
        body(ws.cell(x, 10, f"=IFERROR(D{x}/I{x},0)"), XOF)
        body(ws.cell(x, 11, f"=IFERROR(D{x}/$D${last + 1},0)"), PCT)
    t = last + 1
    body(ws.cell(t, 1, "Total"), bold=True)
    for col, f, fmt in [(4, f"=SUM(D{first}:D{last})", XOF), (5, f"=SUM(E{first}:E{last})", XOF),
                        (6, f"=IFERROR(D{t}/E{t}-1,0)", PCT), (7, f"=SUM(G{first}:G{last})", XOF),
                        (8, f"=IFERROR(D{t}/G{t},0)", PCT), (9, f"=SUM(I{first}:I{last})", NUM),
                        (10, f"=IFERROR(D{t}/I{t},0)", XOF), (11, f"=SUM(K{first}:K{last})", PCT)]:
        body(ws.cell(t, col, f), fmt, bold=True)
    rng = f"H{first}:H{last}"
    red, amber, green = ("FDE2E1", "9B1C1C"), ("FEF3C7", "92400E"), ("DCFCE7", "166534")
    ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0.9"],
                                                  fill=PatternFill("solid", fgColor=red[0]), font=Font(color=red[1], bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="between", formula=["0.9", "0.99999"],
                                                  fill=PatternFill("solid", fgColor=amber[0]), font=Font(color=amber[1], bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=["1"],
                                                  fill=PatternFill("solid", fgColor=green[0]), font=Font(color=green[1], bold=True)))
    ws.cell(t + 1, 1, "Réalisation : rouge < 90 %, orange 90-99 %, vert ≥ 100 % de l'objectif.").font = F(
        size=8, italic=True, color=GREY_TXT)

    # Monthly trend table
    tr = t + 4
    ws.cell(tr - 1, 1, "Tendance mensuelle").font = F(size=12, bold=True)
    header(ws, tr, 1, ["Mois", "CA", "Objectif"])
    for i, mm in enumerate(months):
        x = tr + 1 + i
        body(ws.cell(x, 1, first_of_month(mm)), "mmm yyyy")
        body(ws.cell(x, 2, f"=SUMIFS({d % ('J', 'J')},{d % ('B', 'B')},A{x})"), XOF)
        body(ws.cell(x, 3, f"=SUMIFS({o % ('C', 'C')},{o % ('B', 'B')},A{x})"), XOF)
    tl = tr + len(months)

    # Charts
    ch = BarChart()
    ch.type, ch.grouping, ch.title = "col", "clustered", "CA vs objectif par dépôt"
    ch.add_data(Reference(ws, min_col=4, min_row=top, max_row=last), titles_from_data=True)
    ch.add_data(Reference(ws, min_col=7, min_row=top, max_row=last), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=first, max_row=last))
    ch.series[0].graphicalProperties.solidFill = "257DE0"
    ch.series[1].graphicalProperties.solidFill = "C9CED6"
    _chart_hygiene(ch)
    ch.height, ch.width = 7.5, 15
    ws.add_chart(ch, f"E{tr - 1}")
    lc = BarChart()
    lc.type, lc.title = "col", "Chiffre d'affaires mensuel"
    lc.add_data(Reference(ws, min_col=2, min_row=tr, max_row=tl), titles_from_data=True)
    lc.add_data(Reference(ws, min_col=3, min_row=tr, max_row=tl), titles_from_data=True)
    lc.set_categories(Reference(ws, min_col=1, min_row=tr + 1, max_row=tl))
    lc.series[0].graphicalProperties.solidFill = "257DE0"
    lc.series[1].graphicalProperties.solidFill = "C9CED6"
    _chart_hygiene(lc)
    lc.height, lc.width = 7.5, 11
    ws.add_chart(lc, f"A{tl + 3}")

    widths(ws, dict(A=13, B=20, C=17, D=16, E=17, F=10, G=16, H=12, I=12, J=14, K=10, L=12, M=12, N=12))
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A4"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _chart_hygiene(ch) -> None:
    ch.roundedCorners = False
    ch.legend.position = "b"
    ch.legend.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.y_axis.numFmt = "#,##0"
    ch.y_axis.majorGridlines = None
    ch.y_axis.scaling.min = 0          # bars always start at zero
    ch.title.overlay = False


# ------------------------------------------------------------------ main
def build(month: str | None = None, input_dir: Path = ROOT / "input", out_dir: Path = ROOT / "output") -> Path:
    available = sorted(p.name for p in input_dir.iterdir() if p.is_dir())
    month = month or available[-1]
    if month not in available:
        raise SystemExit(f"No input folder for {month}. Available: {available}")
    months = [m for m in available if m <= month]
    df, log = cleaning.run(input_dir, months)
    n_files = sum(len(list((input_dir / m).glob("*.*"))) for m in months)
    depots = pd.read_csv(input_dir / "depots.csv")
    targets = pd.read_csv(input_dir / "objectifs_2025.csv")
    targets = targets[targets.mois.isin(months)]
    products = pd.read_csv(input_dir / "catalogue.csv").produit.tolist()

    wb = Workbook()
    wb.remove(wb.active)
    n_data = sheet_data(wb, df)
    n_tgt = sheet_targets(wb, targets)
    sheet_products(wb, products, n_data)
    sheet_quality(wb, log, n_files)
    sheet_summary(wb, month, depots, months, n_data, n_tgt, n_files)
    wb.active = 0
    out_dir.mkdir(exist_ok=True)
    path = out_dir / f"Rapport_ventes_{month}.xlsx"
    wb.save(path)
    print(f"{path.name}: {len(df):,} clean rows, {len(log)} logged checks, {n_files} files")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--month", help="YYYY-MM (default: latest folder in input/)")
    build(ap.parse_args().month)

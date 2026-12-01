"""Read every depot export, standardise it and log every correction.

Each function is small and pure so it can be unit-tested. The pipeline never
silently drops or changes a row: every action lands in the issue log that
becomes the "Contrôle qualité" sheet of the report.
"""
from __future__ import annotations

import difflib
import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ["date", "client", "canal", "produit", "quantite", "prix_unitaire"]
FR_MONTHS = {m: i + 1 for i, m in enumerate(
    ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre",
     "decembre"])}


# ------------------------------------------------------------------ parsing
def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_text(s) -> str:
    """Lower-case, no accents, single spaces: the key used to compare names."""
    s = strip_accents(str(s)).lower().replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_amount(x) -> float | None:
    """'1 250 000 FCFA', '1.250.000', '12,0', 4500 -> float. Empty -> None."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).replace(" ", " ").upper().replace("FCFA", "").replace("XOF", "").replace("F CFA", "").strip()
    if not s:
        return None
    s = s.replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):        # 1.250.000 thousands separators
        s = s.replace(".", "")
    s = s.replace(",", ".")                            # decimal comma
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(x, fmt: str | None = None) -> date | None:
    """Handles real dates, Excel serial numbers, explicit formats and French text ('5 mars 2025')."""
    if x is None or (isinstance(x, float) and pd.isna(x)) or str(x).strip() == "":
        return None
    if isinstance(x, (datetime, pd.Timestamp)):
        return x.date()
    if isinstance(x, date):
        return x
    if isinstance(x, (int, float)) and 20000 < x < 80000:   # Excel serial
        return date(1899, 12, 30) + timedelta(days=int(x))
    s = str(x).strip()
    if fmt == "french_text" or re.search(r"[a-zA-Z]", s):
        m = re.fullmatch(r"(\d{1,2})\s+([^\d\s]+)\s+(\d{4})", norm_text(s))
        if m and m.group(2) in FR_MONTHS:
            return date(int(m.group(3)), FR_MONTHS[m.group(2)], int(m.group(1)))
        return None
    for f in ([fmt] if fmt else []) + ["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"]:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


# ------------------------------------------------------------ product match
@dataclass
class ProductMatcher:
    catalogue: pd.DataFrame
    cutoff: float = 0.85
    _keys: dict = field(init=False)

    def __post_init__(self):
        self._keys = {norm_text(p): p for p in self.catalogue.produit}

    def match(self, name) -> tuple[str | None, float]:
        k = norm_text(name)
        if k in self._keys:
            return self._keys[k], 1.0
        best = difflib.get_close_matches(k, self._keys, n=1, cutoff=self.cutoff)
        if not best:
            return None, 0.0
        return self._keys[best[0]], difflib.SequenceMatcher(None, k, best[0]).ratio()


# ------------------------------------------------------------------ pipeline
@dataclass
class Issue:
    fichier: str
    ligne: int | None
    depot: str
    controle: str
    valeur_origine: str
    action: str


def load_config(path: Path = ROOT / "config.toml") -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def read_export(path: Path, cfg: dict) -> pd.DataFrame:
    if path.suffix.lower() == ".xlsx":
        df = pd.read_excel(path, header=cfg.get("header_row", 0), dtype=object)
    else:
        df = pd.read_csv(path, sep=cfg.get("sep", ","), encoding=cfg.get("encoding", "utf-8"), dtype=str,
                         keep_default_na=False)
    df.columns = [str(c).strip() for c in df.columns]
    df["line_no"] = df.index + cfg.get("header_row", 0) + 2       # line number as seen in Excel / a text editor
    return df


def standardise(raw: pd.DataFrame, depot: str, cfg: dict, fname: str, matcher: ProductMatcher,
                issues: list[Issue]) -> pd.DataFrame:
    colmap = {k.strip(): v for k, v in cfg["columns"].items()}
    missing = set(colmap) - set(raw.columns)
    if missing:
        raise ValueError(f"{fname}: expected columns not found: {sorted(missing)}")
    df = raw.rename(columns=colmap)[STANDARD + ["line_no"] + ([cfg["returns_column"]] if "returns_column" in cfg else [])]
    rows = []
    for r in df.itertuples(index=False):
        line = int(r.line_no)
        d = parse_date(r.date, cfg.get("date_format"))
        if d is None:
            issues.append(Issue(fname, line, depot, "Date illisible", str(r.date), "Ligne rejetée"))
            continue
        prod, score = matcher.match(r.produit)
        if prod is None:
            issues.append(Issue(fname, line, depot, "Produit inconnu", str(r.produit), "Ligne rejetée"))
            continue
        if score < 1.0:
            issues.append(Issue(fname, line, depot, "Nom de produit corrigé", str(r.produit),
                                f"Remplacé par « {prod} » (similarité {score:.0%})"))
        qty = parse_amount(r.quantite)
        if qty is None:
            issues.append(Issue(fname, line, depot, "Quantité illisible", str(r.quantite), "Ligne rejetée"))
            continue
        if "returns_column" in cfg and str(getattr(r, cfg["returns_column"])).strip().upper() == "RETOUR":
            qty = -abs(qty)
            issues.append(Issue(fname, line, depot, "Retour client", str(r.quantite), "Quantité passée en négatif"))
        price = parse_amount(r.prix_unitaire)
        cat_price = float(matcher.catalogue.set_index("produit").prix_catalogue[prod])
        if price is None:
            price = cat_price
            issues.append(Issue(fname, line, depot, "Prix manquant", "", f"Prix catalogue appliqué ({cat_price:,.0f})"))
        rows.append(dict(date=d, depot=depot, client=str(r.client).strip(), canal=str(r.canal).strip(), produit=prod,
                         quantite=qty, prix_unitaire=price, fichier=fname, ligne=line))
    return pd.DataFrame(rows)


def dedupe(df: pd.DataFrame, issues: list[Issue]) -> pd.DataFrame:
    key = ["date", "depot", "client", "produit", "quantite", "prix_unitaire"]
    dup = df.duplicated(key, keep="first")
    for r in df[dup].itertuples():
        issues.append(Issue(r.fichier, r.ligne, r.depot, "Doublon", f"{r.client} / {r.produit} / {r.quantite:g}",
                            "Ligne supprimée (déjà présente)"))
    return df[~dup]


def flag_outliers(df: pd.DataFrame, factor: float, issues: list[Issue]) -> None:
    med = df[df.quantite > 0].groupby("produit").quantite.median()
    for r in df.itertuples():
        if r.quantite > factor * med.get(r.produit, float("inf")):
            issues.append(Issue(r.fichier, r.ligne, r.depot, "Quantité inhabituelle", f"{r.quantite:g}",
                                "Conservée - à vérifier"))


def run(input_dir: Path, months: list[str] | None = None, config: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean transactions, issue log) for every month folder found (or the ones asked)."""
    cfg = config or load_config()
    catalogue = pd.read_csv(input_dir / "catalogue.csv")
    matcher = ProductMatcher(catalogue, cfg["rules"]["product_match_cutoff"])
    issues: list[Issue] = []
    frames = []
    folders = sorted(p for p in input_dir.iterdir() if p.is_dir() and (months is None or p.name in months))
    for folder in folders:
        for depot, dcfg in cfg["depots"].items():
            files = sorted(folder.glob(dcfg["pattern"]))
            if not files:
                issues.append(Issue("-", None, depot, "Fichier absent", folder.name, "Dépôt manquant ce mois"))
            for f in files:
                frames.append(standardise(read_export(f, dcfg), depot, dcfg, f.name, matcher, issues))
    df = pd.concat(frames, ignore_index=True)
    df = dedupe(df, issues)
    flag_outliers(df, cfg["rules"]["outlier_factor"], issues)
    df = df.merge(catalogue[["produit", "categorie"]], on="produit", how="left")
    df["montant"] = df.quantite * df.prix_unitaire
    df["mois"] = pd.to_datetime(df.date).dt.strftime("%Y-%m")
    df = df.sort_values(["date", "depot", "client"]).reset_index(drop=True)
    log = pd.DataFrame([i.__dict__ for i in issues])
    return df, log

"""Clean the 83 AMFI monthly category reports into a tidy panel.

Input : data/raw/amfi/am<mon><yyyy>repo.xls (Jan 2020-Nov 2026) listed in
        data/raw/amfi_manifest.csv (official AMFI files, accessed
        2026-12-13; see docs/data-sources.md). Mixed vintages: 66 files are
        xlsx content with an .xls name (openpyxl), 17 are legacy OLE .xls
        (xlrd) -- engine chosen by magic bytes, not by extension.
Output: data/processed/amfi_category_monthly.csv
        docs/category-mapping.md (raw -> normalised name audit table)

One row per month x scheme_type x section x category, INCLUDING subtotal
and total rows (flagged is_subtotal / is_total) and the Fund-of-Funds
(Domestic) memo row (is_memo=True: AMFI states it is already included in
the underlying schemes). NEVER sum subtotal/total/memo rows together with
component categories -- filter them out first.

Category names changed across vintages, most sharply in Aug 2026
(duration -> term renames; Value/Contra, Sectoral/Thematic,
Balanced/Aggressive Hybrid, Index Funds and Other ETFs split into parts).
Pure renames are mapped to one normalised name; pre-split combined
categories keep a distinct "(combined/unsplit, pre-Aug-2026)" label so a
split is never silently read as a continuous series. See
docs/category-mapping.md.

Money values are Rs crore. Net inflow = funds mobilised - redemptions
(SIP + lump sum together; AMFI does not split them in these files).

Usage: python src/clean_amfi.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "raw" / "amfi_manifest.csv"
OUT = ROOT / "data" / "processed" / "amfi_category_monthly.csv"
MAPPING_DOC = ROOT / "docs" / "category-mapping.md"

# Section headings, normalised across vintages.
SECTION_MAP = {
    "Income/Debt Oriented Schemes": "Debt",
    "Debt Schemes": "Debt",
    "Growth/Equity Oriented Schemes": "Equity",
    "Equity Schemes": "Equity",
    "Hybrid Schemes": "Hybrid",
    "Solution Oriented Schemes": "Solution Oriented",
    "Solution Oriented Schemes **": "Solution Oriented",
    "Life Cycle Funds": "Life Cycle",
    "Other Schemes": "Other (index/ETF/FoF)",
    "Index Funds": "Index Funds",
    "Exchange Traded Funds (ETFs)": "ETFs",
    "Overseas Fund of Funds": "Overseas Fund of Funds",
}
SCHEME_TYPES = {"A": "Open ended", "B": "Close ended", "C": "Interval"}

# Pure renames / spelling variants -> one normalised category name.
# (Context-dependent cases are handled in normalise_category below.)
RENAME_MAP = {
    # Aug 2026 debt renames (same slot/scheme counts Jul->Aug 2026)
    "Ultra Short Duration Fund": "Ultra Short Term Fund",
    "Low Duration Fund": "Ultra Short to Short Term Fund",
    "Short Duration Fund": "Short Term Fund",
    "Medium Duration Fund": "Medium Term Fund",
    "Medium to Long Duration Fund": "Medium to Long Term Fund",
    "Long Duration Fund": "Long Term Fund",
    "Dynamic Bond Fund": "Dynamic Term Fund",
    "Banking and PSU Fund": "Banking and PSU Debt Fund",
    "Gilt Fund with 10 year constant duration":
        "10-year Constant Maturity Gilt Fund",
    "Floater Fund": "Floating Interest Rates Fund",
    # Other renames / variants
    "Childrens Fund": "Children's Fund",
    "Childrens' Fund": "Children's Fund",
    "Dynamic Asset Allocation/Balanced Advantage":
        "Balanced Advantage / Dynamic Asset Allocation Fund",
    "Dynamic Asset Allocation/Balanced Advantage Fund":
        "Balanced Advantage / Dynamic Asset Allocation Fund",
    "Balanced Advantage Fund/ Dynamic Asset Allocation":
        "Balanced Advantage / Dynamic Asset Allocation Fund",
    "Multi Asset Allocation": "Multi Asset Allocation Fund",
    "Equity Savings": "Equity Savings Fund",
    "Other Debt": "Other Debt Scheme",
    "Others": "Other Equity Schemes",  # close-ended equity, 2020 label
    "Multi Cap Fund  $$": "Multi Cap Fund",   # Jan-Feb 2021 footnote marker
    "Fixed Term Plan ##": "Fixed Term Plan",  # Aug 2021 footnote marker
    "GOLD ETF": "Gold ETF",
    "Fund of funds investing overseas": "Fund of Funds Investing Overseas",
    "Fund of Funds investing overseas": "Fund of Funds Investing Overseas",
    # Pre-Aug-2026 combined categories that later SPLIT: keep distinct so
    # the combined series is never spliced onto one of its parts.
    "Value Fund/Contra Fund": "Value/Contra Fund (combined, pre-Aug-2026)",
    "Sectoral/Thematic Funds":
        "Sectoral/Thematic Funds (combined, pre-Aug-2026)",
    "Balanced Hybrid Fund/Aggressive Hybrid Fund":
        "Balanced/Aggressive Hybrid Fund (combined, pre-Aug-2026)",
    "Other ETFs": "Other ETFs (unsplit, pre-Aug-2026)",
}
MEMO_RE = re.compile(r"^Fund of Funds Scheme \(Domestic\)\s*\**$")
FOOTNOTE_PREFIXES = ("**", "##", "$$", "Note")


def normalise_category(raw, scheme_type, section):
    """Map a raw AMFI category name to its normalised name.

    Context matters for a few names that mean different things in
    different sections (ELSS open vs close ended; Sectoral Fund in the
    debt vs equity section from Aug 2026; index sub-categories).
    """
    if MEMO_RE.match(raw):
        return "Fund of Funds (Domestic) - memo"
    if raw == "ELSS" and scheme_type == "Open ended":
        return "ELSS (Tax Saver)"
    if raw == "ELSS- Tax Saver Fund":
        return "ELSS (Tax Saver)"
    if raw == "Index Funds" and section == "Other (index/ETF/FoF)":
        # Category row before Aug 2026; from Aug 2026 "Index Funds" is a
        # section heading split into Equity/Debt/Hybrid sub-categories.
        return "Index Funds (unsplit, pre-Aug-2026)"
    if section == "Index Funds":
        return {"Equity Funds": "Index Funds: Equity",
                "Debt Funds": "Index Funds: Debt",
                "Hybrid Fund": "Index Funds: Hybrid"}.get(raw, raw)
    if raw == "Sectoral Fund" and section == "Debt":
        return "Sectoral Debt Fund"
    return RENAME_MAP.get(raw, raw)


def to_number(value):
    """Parse an AMFI cell: numbers, '## 148'/'# 152' scheme counts, '-'."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().strip("#").strip().replace(",", "")
    if text in ("", "-", "nan"):
        return np.nan
    try:
        return float(text)
    except ValueError:
        return np.nan


def parse_file(path, month):
    engine = "openpyxl" if Path(path).read_bytes()[:2] == b"PK" else "xlrd"
    xl = pd.ExcelFile(path, engine=engine)
    df = xl.parse(xl.sheet_names[0], header=None)

    header_row = None
    for i, row in df.iterrows():
        if len(row) > 1 and isinstance(row.iloc[1], str) \
                and "Scheme Name" in row.iloc[1]:
            header_row = i
            break
    if header_row is None:
        raise ValueError(f"{path}: 'Scheme Name' header row not found")

    rows = []
    scheme_type, section = None, None
    for _, row in df.iloc[header_row + 1:].iterrows():
        sr = "" if pd.isna(row.iloc[0]) else str(row.iloc[0]).strip()
        name = "" if pd.isna(row.iloc[1]) else str(row.iloc[1]).strip()
        if not name or name.startswith(FOOTNOTE_PREFIXES):
            continue
        nums = [to_number(row.iloc[c]) if c < len(row) else np.nan
                for c in range(2, 9)]  # schemes..avg AUM (cols 2-8)
        has_numbers = any(not np.isnan(x) for x in nums)

        if sr in SCHEME_TYPES and not has_numbers:
            scheme_type, section = SCHEME_TYPES[sr], None
            continue
        # Section headings carry an uppercase roman numeral (I, II, ...);
        # category rows carry lowercase roman or arabic numerals. This
        # matters for "Index Funds": a category row before Aug 2026, a
        # section heading from Aug 2026.
        is_section_row = name in SECTION_MAP and sr in (
            "I", "II", "III", "IV", "V", "VI", "VII", "VIII")
        if is_section_row and not has_numbers:
            section = SECTION_MAP[name]
            continue
        if not has_numbers:
            continue  # stray label with no data

        is_memo = bool(MEMO_RE.match(name))
        lower = name.lower()
        is_subtotal = lower.startswith("sub total") or lower.startswith("subtotal")
        is_total = lower.startswith("total") or lower.startswith("grand total")
        row_scheme_type, row_section = scheme_type, section
        if is_section_row:
            # Section-named row carrying numbers (e.g. Interval debt, or a
            # zero "Other Schemes" row): it is that section's aggregate.
            row_section = SECTION_MAP[name]
            is_subtotal = True
            category = f"{row_section} (section aggregate)"
        elif is_total:
            row_section = None
            row_scheme_type = ("All" if lower.startswith("grand")
                               else scheme_type)
            category = name
        elif is_memo:
            row_scheme_type, row_section = "Memo", None
            category = normalise_category(name, scheme_type, section)
        else:
            category = normalise_category(name, scheme_type, section)
        rows.append({
            "month": month,
            "scheme_type": row_scheme_type,
            "section": row_section,
            "category_raw": name,
            "category": category,
            "is_subtotal": is_subtotal,
            "is_total": is_total,
            "is_memo": is_memo,
            "no_of_schemes": nums[0],
            "folios": nums[1],
            "funds_mobilised_cr": nums[2],
            "redemptions_cr": nums[3],
            "net_inflow_cr": nums[4],
            "aum_cr": nums[5],
            "avg_aum_cr": nums[6],
            "source_file": str(Path(path).relative_to(ROOT)),
        })
    return rows


def write_mapping_doc(panel):
    comp = panel[~panel.is_subtotal & ~panel.is_total]
    audit = (comp.groupby(["scheme_type", "section", "category_raw",
                           "category"], dropna=False)
             .agg(first_month=("month", "min"), last_month=("month", "max"),
                  months=("month", "nunique"))
             .reset_index()
             .sort_values(["scheme_type", "section", "category",
                           "first_month"]))
    lines = [
        "# AMFI category-name mapping (generated by src/clean_amfi.py)",
        "",
        "Raw AMFI category names changed across vintages. Pure renames are",
        "mapped to one normalised `category`; categories that SPLIT in",
        "Aug 2026 keep a distinct pre-split label so the combined series",
        "is never spliced onto one of its parts. Regenerate by re-running",
        "`src/clean_amfi.py`; do not edit by hand.",
        "",
        "## Known breaks / events (read before plotting long series)",
        "",
        "- **Jan 2021:** Flexi Cap Fund appears; many Multi Cap funds were",
        "  re-categorised as Flexi Cap (AMFI footnote in Jan/Feb 2021",
        "  files, incl. negative mobilised/redemption figures for Multi",
        "  Cap in those months). Multi Cap pre/post Jan 2021 is not the",
        "  same population.",
        "- **Aug 2026 recategorisation:** debt duration names become",
        "  'term' names (mapped below); Value/Contra, Sectoral/Thematic,",
        "  Balanced/Aggressive Hybrid split into separate categories;",
        "  Index Funds split into Equity/Debt/Hybrid; Other ETFs split",
        "  into Equity/Debt/Hybrid/Gold/Silver/Other/overseas ETFs",
        "  (Silver ETF was inside Other ETFs before); Life Cycle Funds",
        "  appear; a small Sectoral Debt Fund appears; Capital Protection",
        "  Oriented Schemes (close ended, already 0 schemes/AUM in",
        "  Jul 2026) disappear.",
        "- **Fund of Funds (Domestic)** is a memo row (`is_memo=True`):",
        "  AMFI states it is already included in the underlying schemes.",
        "  Never add it to category or industry totals.",
        "- Subtotal/total rows are flagged (`is_subtotal`/`is_total`) and",
        "  must be filtered out before summing components.",
        "",
        "## Raw -> normalised audit (component + memo rows)",
        "",
        "| Scheme type | Section | Raw name | Normalised category |"
        " First | Last | Months |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in audit.iterrows():
        lines.append(
            f"| {r.scheme_type} | {r.section} | {r.category_raw} | "
            f"{r.category} | {r.first_month} | {r.last_month} | "
            f"{r.months} |")
    lines.append("")
    MAPPING_DOC.write_text("\n".join(lines))


def main():
    manifest = pd.read_csv(MANIFEST)
    all_rows = []
    for _, rec in manifest.iterrows():
        all_rows.extend(parse_file(ROOT / rec["file"], rec["month"]))
    # Rows stay in original within-month report order (manifest is
    # chronological), which keeps subtotals after their components.
    panel = pd.DataFrame(all_rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(OUT, index=False)
    write_mapping_doc(panel)

    months = sorted(panel.month.unique())
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(panel)} rows, "
          f"{len(months)} months ({months[0]}..{months[-1]})")
    print(f"  component rows: {(~panel.is_subtotal & ~panel.is_total & ~panel.is_memo).sum()}"
          f" | subtotals: {panel.is_subtotal.sum()}"
          f" | totals: {panel.is_total.sum()} | memo: {panel.is_memo.sum()}")
    print(f"  normalised categories: {panel.category.nunique()}")
    print(f"Wrote {MAPPING_DOC.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

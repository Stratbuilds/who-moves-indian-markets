"""Clean AMFI SIP statistics into a monthly series.

Input : data/raw/amfi_sip_page.html (official AMFI page
        https://www.amfiindia.com/mutual-fund, accessed 2026-12-13;
        see docs/data-sources.md). Two HTML tables:
          1. SIP contribution (Rs crore) by month x financial year,
             FY2016-17 on -- full Jan 2020-Nov 2026 coverage.
          2. SIP account details (outstanding / new registered /
             discontinued-or-tenure-completed / contributing accounts,
             SIP contribution, SIP AUM) -- monthly rows for the current
             FY only (Apr-Nov 2026); earlier rows are FY aggregates and
             are NOT spread across months.
Output: data/processed/sip_monthly.csv, one row per month
        Jan 2020-Nov 2026. Account columns are null outside
        Apr-Nov 2026 -- never fabricated or interpolated.

Integrity: SIP contribution is GROSS money paid in through SIPs across
all scheme types. It is not net inflow and not equity-only; do not
compare it directly with net category flows without that caveat.
Stoppage ratio = discontinued / new registered x 100; discontinued
includes tenure completions, so it is not "share of investors quitting".

Usage: python src/clean_sip.py
"""
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "amfi_sip_page.html"
OUT = ROOT / "data" / "processed" / "sip_monthly.csv"
START, END = "2020-01", "2026-11"
MONTH_NUM = {m: i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"])}
MONTH_NUM.update({"Jun": 6, "Sept": 9, "Sep": 9})


def parse_contribution(table):
    """Table 1: rows = calendar month names, columns = FYs."""
    table = table.copy()
    table.columns = [c[-1] if isinstance(c, tuple) else c
                     for c in table.columns]
    month_col = table.columns[0]
    records = {}
    for _, row in table.iterrows():
        label = str(row[month_col]).strip()
        if label not in MONTH_NUM:
            continue  # skips the "Total during FY" row
        m = MONTH_NUM[label]
        for col in table.columns[1:]:
            fy = re.match(r"FY\s*(\d{4})", str(col))
            if not fy or pd.isna(row[col]):
                continue
            fy_start = int(fy.group(1))
            year = fy_start if m >= 4 else fy_start + 1  # Indian FY Apr-Mar
            records[f"{year:04d}-{m:02d}"] = float(row[col])
    return records


def parse_accounts(table):
    """Table 2: monthly rows like 'Nov-26' / 'July -26' only.

    FY aggregate rows ('Apr 26- Nov 26', 'Apr 25 - Mar 26', ...) are
    deliberately skipped: they are period totals, not monthly values.
    Account counts are in lakh, as published.
    """
    cols = {str(c).lower(): c for c in table.columns}

    def find(*keys):
        for low, orig in cols.items():
            if all(k in low for k in keys):
                return orig
        raise KeyError(keys)

    c_month = table.columns[0]
    c_out = find("outstanding")
    c_new = find("new")
    c_disc = find("discontinued")
    c_contrib_accts = find("contributing")
    c_contrib = find("contribution")
    c_aum = find("aum")
    abbr = {name[:3].lower(): num for name, num in MONTH_NUM.items()}
    records = {}
    for _, row in table.iterrows():
        label = str(row[c_month]).strip()
        m = re.fullmatch(r"([A-Za-z]+)\s*-\s*(\d{2})", label)
        if not m or m.group(1)[:3].lower() not in abbr:
            continue
        month = f"20{m.group(2)}-{abbr[m.group(1)[:3].lower()]:02d}"
        records[month] = {
            "sip_accounts_outstanding_lakh": row[c_out],
            "sip_new_registered_lakh": row[c_new],
            "sip_discontinued_lakh": row[c_disc],
            "sip_accounts_contributing_lakh": row[c_contrib_accts],
            "sip_contribution_check_cr": row[c_contrib],
            "sip_aum_cr": row[c_aum],
        }
    return records


def main():
    tables = pd.read_html(io.StringIO(RAW.read_text(errors="ignore")))
    if len(tables) < 2:
        raise ValueError(f"expected 2 SIP tables, found {len(tables)}")
    contribution = parse_contribution(tables[0])
    accounts = parse_accounts(tables[1])

    months = [str(p) for p in pd.period_range(START, END, freq="M")]
    rows = []
    for month in months:
        if month not in contribution:
            raise ValueError(f"SIP contribution missing for {month}")
        rec = {"month": month, "sip_contribution_cr": contribution[month]}
        acct = accounts.get(month, {})
        for field in ("sip_accounts_outstanding_lakh",
                      "sip_new_registered_lakh", "sip_discontinued_lakh",
                      "sip_accounts_contributing_lakh", "sip_aum_cr"):
            rec[field] = acct.get(field, np.nan)
        # Cross-check: contribution in both tables must agree where both
        # exist (Apr-Nov 2026).
        if "sip_contribution_check_cr" in acct:
            assert float(acct["sip_contribution_check_cr"]) == \
                contribution[month], f"contribution mismatch {month}"
        new, disc = rec["sip_new_registered_lakh"], \
            rec["sip_discontinued_lakh"]
        rec["sip_stoppage_ratio_pct"] = (
            disc / new * 100 if pd.notna(new) and pd.notna(disc) and new
            else np.nan)
        rows.append(rec)

    df = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    acct_months = df.loc[df.sip_new_registered_lakh.notna(), "month"]
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(df)} rows "
          f"({df.month.min()}..{df.month.max()})")
    print(f"  SIP contribution (gross, Rs cr): Jan 2020 "
          f"{df.iloc[0].sip_contribution_cr:,.0f} -> Nov 2026 "
          f"{df.iloc[-1].sip_contribution_cr:,.0f}")
    print(f"  account details present: {len(acct_months)} months "
          f"({acct_months.min()}..{acct_months.max()}), null elsewhere")


if __name__ == "__main__":
    main()

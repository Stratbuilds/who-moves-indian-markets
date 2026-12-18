"""Clean daily FII/FPI & DII flows; aggregate monthly + rolling 20 sessions.

Inputs (raw, unchanged; provenance in docs/data-sources.md):
  data/raw/fii_dii_daily_fiimarkets.csv   daily, accessed 2026-12-13
  data/raw/fpi_monthly_fiimarkets.csv     NSDL FPI monthly, accessed
                                          2026-12-14 (fetch_fii_dii_monthly.py)
  data/raw/dii_monthly_fiimarkets.csv     NSE DII monthly by type,
                                          Jan 2021 on, accessed 2026-12-14
  Secondary aggregator (fii.markets) republishing official NSDL / NSE /
  SEBI series; NSE has no official free bulk archive of the daily
  provisional series (latest day only).

Outputs:
  data/processed/fii_dii_daily_clean.csv
      date, fpi_nsdl_cr, dii_nse_cr, mf_sebi_cr, fpi_nse_cr,
      dii_nsdl_cr, and rolling 20-session sums (*_20d_cr).
  data/processed/fii_dii_monthly.csv
      One row per month Jan 2020-Nov 2026: trading-day counts, coverage
      flags, sums of the daily series, and the monthly companion series
      (preferred monthly figures where they exist).

Definitions / integrity:
  - fpi_nsdl_cr : FPI net equity flow, NSDL custodian-based (final).
                  ~1-2 reporting days missing most months, so the sum of
                  daily values is NOT the official monthly total; use
                  fpi_nsdl_monthly_cr (NSDL monthly table) for months.
  - dii_nse_cr  : DII net cash-market flow, NSE category turnover
                  (banks + insurers + mutual funds in the daily file),
                  from 2023-01-31 only. NSE figures are provisional in
                  nature. Daily-aggregated monthly DII is reported only
                  where daily coverage is complete (every trading day);
                  Jan 2023 (1 of 21 days) is flagged partial and left
                  null rather than presenting a 1-day sum as a month.
  - mf_sebi_cr  : mutual funds' net equity trades, SEBI. MF is a SUBSET
                  of DII -- never add MF flows to DII flows.
  - fpi_nse_cr  : FPI net flow as NSE category turnover reports it
                  (provisional; different series from NSDL FPI -- do not
                  mix the two in one calculation).
  - dii_monthly_total_cr: NSE DII monthly total incl. DFI + NPS, so it
                  differs from the sum of daily dii_nse_cr (which has no
                  DFI/NPS rows) -- see docs/validation-report.md.
  - Rolling 20-session sums require 20 non-null sessions in the window;
    a window containing a missing day is null, not a partial sum.
  - Correlation is not causation; nothing here is investment advice.

Usage: python src/clean_fii_dii.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DAILY_OUT = ROOT / "data" / "processed" / "fii_dii_daily_clean.csv"
MONTHLY_OUT = ROOT / "data" / "processed" / "fii_dii_monthly.csv"
SERIES = ["fpi_nsdl_cr", "dii_nse_cr", "mf_sebi_cr", "fpi_nse_cr"]


def rolling20(s):
    """20-session rolling sum; null unless all 20 sessions are present."""
    total = s.rolling(20).sum()
    count = s.rolling(20).count()
    return total.where(count == 20)


def coverage(non_null, trading_days):
    if non_null == 0:
        return "missing"
    if non_null == trading_days:
        return "complete"
    return "partial"


def main():
    raw = pd.read_csv(RAW / "fii_dii_daily_fiimarkets.csv",
                      parse_dates=["date"]).sort_values("date")
    daily = pd.DataFrame({
        "date": raw["date"].dt.strftime("%Y-%m-%d"),
        "fpi_nsdl_cr": raw["fpi"],
        "dii_nse_cr": raw["dii"],
        "mf_sebi_cr": raw["mf"],
        "fpi_nse_cr": raw["fpi_nse"],
        "dii_nsdl_cr": raw["dii_nsdl"],
    })
    for col in SERIES + ["dii_nsdl_cr"]:
        daily[f"{col.removesuffix('_cr')}_20d_cr"] = rolling20(daily[col])
    DAILY_OUT.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(DAILY_OUT, index=False)
    print(f"Wrote {DAILY_OUT.relative_to(ROOT)}: {len(daily)} rows "
          f"({daily.date.min()}..{daily.date.max()})")
    for col in SERIES:
        s = daily.loc[daily[col].notna(), "date"]
        print(f"  {col}: {len(s)} non-null"
              + (f" ({s.min()}..{s.max()})" if len(s) else ""))

    # ---- Monthly aggregation of the daily series ----
    d = daily.copy()
    d["month"] = d["date"].str[:7]
    months = [str(p) for p in pd.period_range("2020-01", "2026-11",
                                              freq="M")]
    rows = []
    for month in months:
        g = d[d.month == month]
        rec = {"month": month, "trading_days": len(g)}
        for col in SERIES:
            n = int(g[col].notna().sum())
            rec[f"{col.removesuffix('_cr')}_days"] = n
            rec[f"{col.removesuffix('_cr')}_coverage"] = coverage(
                n, len(g))
            # Sum of available daily values (null if none). For DII this
            # is only meaningful with complete coverage -- enforced below.
            rec[f"{col.removesuffix('_cr')}_daily_sum_cr"] = (
                g[col].sum() if n else np.nan)
        if rec["dii_nse_coverage"] != "complete":
            rec["dii_nse_daily_sum_cr"] = np.nan
        rows.append(rec)
    monthly = pd.DataFrame(rows)

    # ---- Monthly companions (preferred monthly figures) ----
    fpi_m = pd.read_csv(RAW / "fpi_monthly_fiimarkets.csv").rename(columns={
        "equity": "fpi_nsdl_monthly_equity_cr",
        "debt": "fpi_nsdl_monthly_debt_cr",
        "total": "fpi_nsdl_monthly_total_cr"})
    monthly = monthly.merge(
        fpi_m[["month", "fpi_nsdl_monthly_equity_cr",
               "fpi_nsdl_monthly_debt_cr", "fpi_nsdl_monthly_total_cr"]],
        on="month", how="left")

    dii_m = pd.read_csv(RAW / "dii_monthly_fiimarkets.csv").rename(columns={
        "bank": "dii_monthly_bank_cr", "dfi": "dii_monthly_dfi_cr",
        "insurance": "dii_monthly_insurance_cr",
        "mf": "dii_monthly_mf_cr", "nps": "dii_monthly_nps_cr",
        "total": "dii_monthly_total_cr"})
    monthly = monthly.merge(dii_m, on="month", how="left")

    monthly.to_csv(MONTHLY_OUT, index=False)
    complete = monthly.loc[monthly.dii_nse_coverage == "complete", "month"]
    print(f"Wrote {MONTHLY_OUT.relative_to(ROOT)}: {len(monthly)} rows "
          f"({monthly.month.min()}..{monthly.month.max()})")
    print(f"  DII daily-aggregated monthly: complete "
          f"{complete.min()}..{complete.max()} ({len(complete)} months); "
          f"Jan 2023 partial -> null; before that missing")
    print(f"  FPI monthly companion (NSDL equity): "
          f"{monthly.fpi_nsdl_monthly_equity_cr.notna().sum()} months; "
          f"DII monthly companion (NSE by type): "
          f"{monthly.dii_monthly_total_cr.notna().sum()} months "
          f"({monthly.loc[monthly.dii_monthly_total_cr.notna(), 'month'].min()}"
          f"..{monthly.loc[monthly.dii_monthly_total_cr.notna(), 'month'].max()})")


if __name__ == "__main__":
    main()

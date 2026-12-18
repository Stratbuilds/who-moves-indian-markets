"""FII/DII four-regime analysis (2026-12-15).

Monthly regimes Jan 2021-Nov 2026 use the monthly companion series
(FPI monthly equity, NSDL + DII monthly total by type, NSE) - never spliced
with daily sums. Daily/rolling-20 regimes from Jan 2023 use the daily series
(FPI-NSDL + DII-NSE provisional-nature). DII includes MF; MF never added.
Nifty monthly returns are official NSE month-end; daily forward returns use
the aggregator's Nifty close (cross-checked at month-ends in findings).
Correlation is not causation; no investment advice.
Outputs: regime_monthly.csv, regime_monthly_summary.csv,
regime_daily_rolling.csv, regime_daily_summary.csv in data/processed/.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["both_buy", "fpi_sell_dii_buy", "fpi_buy_dii_sell", "both_sell"]


def regime(fpi: pd.Series, dii: pd.Series) -> pd.Series:
    return np.select(
        [(fpi >= 0) & (dii >= 0), (fpi < 0) & (dii >= 0),
         (fpi >= 0) & (dii < 0), (fpi < 0) & (dii < 0)],
        REGIMES, default="unknown")


def summarise(df: pd.DataFrame, ret_col: str) -> pd.DataFrame:
    rows = []
    for reg in REGIMES:
        g = df[df.regime == reg][ret_col].dropna()
        if len(g) == 0:
            rows.append({"regime": reg, "n": 0})
            continue
        rows.append({
            # share of observations with a known outcome (daily: last 20
            # classified sessions have no forward return yet)
            "regime": reg, "n": len(g),
            "share_pct": round(100 * len(g) / df[ret_col].notna().sum(), 1),
            "mean_return_pct": round(g.mean(), 2), "median_return_pct": round(g.median(), 2),
            "hit_rate_pct": round(100 * (g > 0).mean(), 1),
            "worst_return_pct": round(g.min(), 2), "best_return_pct": round(g.max(), 2),
            "std_return_pct": round(g.std(), 2),
        })
    return pd.DataFrame(rows)


def main() -> None:
    monthly = pd.read_csv(ROOT / "data/processed/fii_dii_monthly.csv")
    nifty = pd.read_csv(ROOT / "data/processed/nifty50_monthly.csv")
    m = monthly.merge(nifty[["month", "close", "monthly_return_pct"]], on="month", how="left")
    m = m[(m.month >= "2021-01") & m.dii_monthly_total_cr.notna()].copy()
    m["regime"] = regime(m.fpi_nsdl_monthly_equity_cr, m.dii_monthly_total_cr)
    m["combined_cr"] = m.fpi_nsdl_monthly_equity_cr + m.dii_monthly_total_cr
    m["next_month_return_pct"] = m.monthly_return_pct.shift(-1)
    cols = ["month", "fpi_nsdl_monthly_equity_cr", "dii_monthly_total_cr",
            "dii_monthly_mf_cr", "combined_cr", "regime", "close",
            "monthly_return_pct", "next_month_return_pct"]
    m[cols].round(2).to_csv(ROOT / "data/processed/regime_monthly.csv", index=False)
    summ = summarise(m, "monthly_return_pct")
    summ_next = summarise(m, "next_month_return_pct").rename(
        columns={c: "next_" + c for c in
                 ["mean_return_pct", "median_return_pct", "hit_rate_pct", "worst_return_pct"]})
    summ = summ.merge(summ_next[["regime"] + [c for c in summ_next if c.startswith("next_")]],
                      on="regime", how="left")
    summ.to_csv(ROOT / "data/processed/regime_monthly_summary.csv", index=False)
    print(f"Monthly regimes: {len(m)} months {m.month.min()}..{m.month.max()}")
    print(summ.to_string(index=False))
    print("\nRegime months:")
    for reg in REGIMES:
        print(reg, list(m.loc[m.regime == reg, "month"]))

    # Daily rolling-20 regimes (Jan 2023+, both series present)
    daily = pd.read_csv(ROOT / "data/processed/fii_dii_daily_clean.csv", parse_dates=["date"])
    raw = pd.read_csv(ROOT / "data/raw/fii_dii_daily_fiimarkets.csv", parse_dates=["date"])
    d = daily.merge(raw[["date", "nifty"]], on="date", how="left")
    d = d[d.fpi_nsdl_20d_cr.notna() & d.dii_nse_20d_cr.notna()].copy()
    d["regime"] = regime(d.fpi_nsdl_20d_cr, d.dii_nse_20d_cr)
    d["fwd_20d_return_pct"] = 100 * (d.nifty.shift(-20) / d.nifty - 1)
    d[["date", "fpi_nsdl_20d_cr", "dii_nse_20d_cr", "regime", "nifty",
       "fwd_20d_return_pct"]].round(2).to_csv(
        ROOT / "data/processed/regime_daily_rolling.csv", index=False)
    dsumm = summarise(d, "fwd_20d_return_pct")
    dsumm.to_csv(ROOT / "data/processed/regime_daily_summary.csv", index=False)
    print(f"\nDaily rolling-20 regimes: {len(d)} sessions "
          f"{d.date.min().date()}..{d.date.max().date()} (forward 20-session Nifty return)")
    print(dsumm.to_string(index=False))

    # Correlations (descriptive only)
    for label, x, y in [
        ("monthly FPI vs same-month Nifty return", m.fpi_nsdl_monthly_equity_cr, m.monthly_return_pct),
        ("monthly DII vs same-month Nifty return", m.dii_monthly_total_cr, m.monthly_return_pct),
        ("monthly combined vs same-month Nifty return", m.combined_cr, m.monthly_return_pct),
        ("monthly FPI vs next-month Nifty return", m.fpi_nsdl_monthly_equity_cr, m.next_month_return_pct),
        ("monthly DII vs next-month Nifty return", m.dii_monthly_total_cr, m.next_month_return_pct),
    ]:
        pair = pd.concat([x, y], axis=1).dropna()
        print(f"corr {label}: r={pair.iloc[:,0].corr(pair.iloc[:,1]):.3f} (n={len(pair)})")


if __name__ == "__main__":
    main()

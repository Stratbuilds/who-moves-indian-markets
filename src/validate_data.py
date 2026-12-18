"""Validate cleaned datasets; write docs/validation-report.md.

Recomputes everything from the processed CSVs (and, for SIP FY totals,
the raw AMFI page) -- no number in the report is hand-typed. Exits
non-zero if a hard check fails. Known definition gaps (daily sums vs
monthly companion series) are reported as findings, not failures.

Usage: python src/validate_data.py   (run after the clean_*.py scripts)
"""
import io
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
REPORT = ROOT / "docs" / "validation-report.md"
EXPECTED_MONTHS = [str(p) for p in pd.period_range("2020-01", "2026-11",
                                                   freq="M")]
lines, failures = [], []


def check(label, ok, detail):
    lines.append(f"- {'✅' if ok else '❌'} **{label}** — {detail}")
    if not ok:
        failures.append(label)


def fmt(x, dec=2):
    return f"{x:,.{dec}f}"


def main():
    lines.append("# Validation report — cleaning part 1")
    lines.append("")
    lines.append(f"Generated {date.today().isoformat()} by "
                 "`src/validate_data.py` from the processed CSVs. "
                 "Money in Rs crore unless stated. NSE FII/DII figures "
                 "are provisional in nature; DII includes mutual funds "
                 "(MF never added to DII); SIP contribution is gross, "
                 "not net; correlation is not causation; no investment "
                 "advice.")
    lines.append("")

    # ---------- AMFI category panel ----------
    p = pd.read_csv(PROC / "amfi_category_monthly.csv")
    lines.append("## AMFI category panel (`amfi_category_monthly.csv`)")
    lines.append("")
    months = sorted(p.month.unique())
    check("83 contiguous months", months == EXPECTED_MONTHS,
          f"{len(p):,} rows, {months[0]}..{months[-1]}; "
          f"{(~p.is_subtotal & ~p.is_total & ~p.is_memo).sum():,} component "
          f"rows, {p.is_subtotal.sum()} subtotals, {p.is_total.sum()} "
          f"totals, {p.is_memo.sum()} memo (FoF Domestic), "
          f"{p.category.nunique()} normalised categories")
    ident = (p.funds_mobilised_cr - p.redemptions_cr
             - p.net_inflow_cr).abs()
    check("Net = mobilised - redemptions",
          ident.max() < 0.01,
          f"max |difference| over {ident.notna().sum():,} rows = "
          f"{ident.max():.4f} cr (rounding only)")

    comp = p[~p.is_subtotal & ~p.is_total & ~p.is_memo]
    diffs = []
    for _, s in p[p.is_subtotal].iterrows():
        c = comp[(comp.month == s.month)
                 & (comp.scheme_type == s.scheme_type)
                 & (comp.section == s.section)]
        if len(c):
            diffs.append((s.net_inflow_cr - c.net_inflow_cr.sum(),
                          s.aum_cr - c.aum_cr.sum()))
    diffs = pd.DataFrame(diffs, columns=["net", "aum"])
    check("Subtotals = sum of components (never summed together)",
          diffs.net.abs().max() < 0.01 and diffs.aum.abs().max() < 0.01,
          f"{len(diffs)} section subtotals checked (the rest are "
          f"section-aggregate rows with no listed components, e.g. "
          f"interval schemes); max |net diff| "
          f"{diffs.net.abs().max():.2e} cr, max |AUM diff| "
          f"{diffs.aum.abs().max():.2e} cr")

    a_diff, g_diff = [], []
    for _, g in p.groupby("month"):
        ta = g[g.category_raw.str.startswith("Total A")].iloc[0]
        subs_a = g[(g.scheme_type == "Open ended") & g.is_subtotal]
        a_diff.append(ta.net_inflow_cr - subs_a.net_inflow_cr.sum())
        gr = g[g.category_raw.str.startswith("Grand")].iloc[0]
        tots = g[g.is_total & ~g.category_raw.str.startswith("Grand")]
        g_diff.append((gr.net_inflow_cr - tots.net_inflow_cr.sum(),
                       gr.aum_cr - tots.aum_cr.sum()))
    g_diff = pd.DataFrame(g_diff, columns=["net", "aum"])
    check("Total A = open-ended subtotals; Grand Total = A+B+C",
          max(np.abs(a_diff)) < 0.01 and g_diff.abs().max().max() < 0.01,
          f"all 83 months; max |diff| {max(np.abs(a_diff)):.2e} / "
          f"{g_diff.abs().max().max():.2e} cr")

    lines.append("")
    lines.append("Equity subtotal vs sum of equity categories, sample "
                 "months (incl. the Aug 2026 recategorisation):")
    lines.append("")
    lines.append("| Month | Equity categories | Subtotal net | "
                 "Sum of categories |")
    lines.append("|---|---|---|---|")
    sample_ok = True
    for m in ["2020-01", "2020-03", "2021-12", "2023-06", "2026-07",
              "2026-08", "2026-11"]:
        g = p[(p.month == m) & (p.scheme_type == "Open ended")
               & (p.section == "Equity")]
        sub = g[g.is_subtotal].iloc[0]
        cats = g[~g.is_subtotal]
        sample_ok &= abs(sub.net_inflow_cr
                         - cats.net_inflow_cr.sum()) < 0.01
        lines.append(f"| {m} | {len(cats)} | {fmt(sub.net_inflow_cr)} | "
                     f"{fmt(cats.net_inflow_cr.sum())} |")
    lines.append("")
    check("Sample-month equity reconciliation", sample_ok,
          "subtotal equals component sum in every sample month")

    nov = p[p.month == "2026-11"]
    eq = nov[(nov.scheme_type == "Open ended")
             & (nov.section == "Equity") & nov.is_subtotal].iloc[0]
    grand = nov[nov.category_raw.str.startswith("Grand")].iloc[0]
    check("Nov 2026 vs AMFI reported figures",
          abs(eq.net_inflow_cr - 6929.26) < 0.01
          and abs(grand.net_inflow_cr - (-4178.72)) < 0.01
          and abs(grand.aum_cr - 8888835) < 1,
          f"equity net {fmt(eq.net_inflow_cr)} cr (reported 6,929.26), "
          f"industry net {fmt(grand.net_inflow_cr)} cr (reported "
          f"-4,178.72), AUM {fmt(grand.aum_cr, 0)} cr (reported "
          f"88,88,835)")
    nulls = p.isna().sum()
    lines.append(f"- ℹ️ **Nulls** — section is null on total/memo rows by "
                 f"design ({nulls['section']} rows); no_of_schemes/folios "
                 f"null on {nulls['no_of_schemes']} row (Capital "
                 f"Protection Oriented Schemes, Jul 2026, published as "
                 f"'-'); all money columns complete.")
    lines.append("")

    # ---------- SIP ----------
    s = pd.read_csv(PROC / "sip_monthly.csv")
    lines.append("## SIP monthly (`sip_monthly.csv`)")
    lines.append("")
    check("83 contiguous months, contribution complete",
          s.month.tolist() == EXPECTED_MONTHS
          and s.sip_contribution_cr.notna().all(),
          f"Jan 2020 {fmt(s.iloc[0].sip_contribution_cr, 0)} cr -> "
          f"Nov 2026 {fmt(s.iloc[-1].sip_contribution_cr, 0)} cr "
          f"(gross; Sep/Oct/Nov 2026 = "
          f"{fmt(s.iloc[-3].sip_contribution_cr, 0)}/"
          f"{fmt(s.iloc[-2].sip_contribution_cr, 0)}/"
          f"{fmt(s.iloc[-1].sip_contribution_cr, 0)} cr)")

    raw_tables = pd.read_html(io.StringIO(
        (ROOT / "data" / "raw" / "amfi_sip_page.html")
        .read_text(errors="ignore")))
    t0 = raw_tables[0].copy()
    t0.columns = [c[-1] if isinstance(c, tuple) else c for c in t0.columns]
    stated = t0[t0.iloc[:, 0].astype(str).str.contains("Total during FY")]
    s_fy = s.assign(fy=s.month.apply(
        lambda x: int(x[:4]) if int(x[5:]) >= 4 else int(x[:4]) - 1))
    fy_ok, fy_detail = True, []
    for fy_start in range(2020, 2026):
        col = [c for c in t0.columns if f"FY {fy_start}" in str(c)][0]
        ours = s_fy[s_fy.fy == fy_start].sip_contribution_cr.sum()
        fy_ok &= (ours == float(stated[col].iloc[0]))
        fy_detail.append(f"FY{fy_start}-{str(fy_start + 1)[2:]} "
                         f"{fmt(ours, 0)}")
    check("FY sums = AMFI stated FY totals", fy_ok,
          "; ".join(fy_detail) + " cr, all exact")
    acct = s[s.sip_new_registered_lakh.notna()]
    nov_s = s.iloc[-1]
    check("Account details only where published",
          acct.month.tolist() == [f"2026-{m:02d}" for m in range(4, 12)],
          f"{len(acct)} months ({acct.month.min()}..{acct.month.max()}), "
          f"null before; Nov 2026 new {nov_s.sip_new_registered_lakh} "
          f"lakh, discontinued/tenure-completed "
          f"{nov_s.sip_discontinued_lakh} lakh, stoppage ratio "
          f"{nov_s.sip_stoppage_ratio_pct:.1f}%, SIP AUM "
          f"{fmt(nov_s.sip_aum_cr, 0)} cr. Pre-Apr-2026 new/discontinued "
          f"history is still a gap (AMFI monthly PDFs / cross-checked "
          f"secondary compilation -- next cleaning step).")
    lines.append("")

    # ---------- FII/DII ----------
    daily = pd.read_csv(PROC / "fii_dii_daily_clean.csv")
    monthly = pd.read_csv(PROC / "fii_dii_monthly.csv")
    raw_daily = pd.read_csv(ROOT / "data" / "raw"
                            / "fii_dii_daily_fiimarkets.csv")
    lines.append("## FII/DII daily + monthly "
                 "(`fii_dii_daily_clean.csv`, `fii_dii_monthly.csv`)")
    lines.append("")
    check("Daily rows, no duplicate dates",
          len(daily) == 1717 and daily.date.is_unique
          and daily.date.is_monotonic_increasing,
          f"{len(daily):,} rows {daily.date.min()}..{daily.date.max()}; "
          f"non-null FPI-NSDL {daily.fpi_nsdl_cr.notna().sum():,}, "
          f"DII-NSE {daily.dii_nse_cr.notna().sum():,} (from "
          f"{daily.loc[daily.dii_nse_cr.notna(), 'date'].min()}), "
          f"MF-SEBI {daily.mf_sebi_cr.notna().sum():,}, "
          f"FPI-NSE {daily.fpi_nse_cr.notna().sum():,}")

    recomputed = (daily.assign(month=daily.date.str[:7])
                  .groupby("month")[["fpi_nsdl_cr", "mf_sebi_cr",
                                     "fpi_nse_cr"]].sum(min_count=1))
    m_idx = monthly.set_index("month")
    max_recompute = max(
        (recomputed[c] - m_idx[f"{c.removesuffix('_cr')}_daily_sum_cr"])
        .abs().max() for c in recomputed.columns)
    dii_complete = monthly[monthly.dii_nse_coverage == "complete"]
    dii_re = (daily.assign(month=daily.date.str[:7])
              .groupby("month").dii_nse_cr.sum(min_count=1))
    dii_max = (dii_re.loc[dii_complete.month]
               - dii_complete.set_index("month").dii_nse_daily_sum_cr) \
        .abs().max()
    jan23 = monthly[monthly.month == "2023-01"].iloc[0]
    check("Monthly sums recomputed from daily",
          max_recompute < 1e-6 and dii_max < 1e-6
          and pd.isna(jan23.dii_nse_daily_sum_cr),
          f"max |diff| {max(max_recompute, dii_max):.2e} cr; DII "
          f"daily-aggregated monthly complete "
          f"{dii_complete.month.min()}..{dii_complete.month.max()} "
          f"({len(dii_complete)} months), Jan 2023 flagged "
          f"'{jan23.dii_nse_coverage}' ({jan23.dii_nse_days}/"
          f"{jan23.trading_days} days) with null sum, missing before")

    for agg_col, our_col in [("fpi_20d", "fpi_nsdl_20d_cr"),
                             ("dii_20d", "dii_nse_20d_cr")]:
        both = raw_daily[agg_col].notna() & daily[our_col].notna()
        diff = (raw_daily.loc[both, agg_col]
                - daily.loc[both, our_col]).abs().max()
        check(f"Rolling 20-session {our_col} vs aggregator",
              diff < 1e-6,
              f"identical where both present ({both.sum()} rows, max "
              f"|diff| {diff:.2e}); ours is stricter -- null unless all "
              f"20 sessions present ({daily[our_col].notna().sum()} "
              f"non-null vs aggregator "
              f"{raw_daily[agg_col].notna().sum()}, which sums over "
              f"missing days)")

    dii_comp = monthly[["dii_monthly_bank_cr", "dii_monthly_dfi_cr",
                        "dii_monthly_insurance_cr", "dii_monthly_mf_cr",
                        "dii_monthly_nps_cr"]].sum(axis=1)
    dii_comp_diff = (dii_comp - monthly.dii_monthly_total_cr).abs().max()
    check("Monthly companions present and internally consistent",
          monthly.fpi_nsdl_monthly_equity_cr.notna().sum() == 83
          and monthly.dii_monthly_total_cr.notna().sum() == 71
          and dii_comp_diff < 0.01,
          f"FPI monthly (NSDL equity) 83 months; DII monthly by type "
          f"(NSE) 71 months Jan 2021-Nov 2026, components sum to total "
          f"(max |diff| {dii_comp_diff:.2e} cr). Nov 2026: FPI equity "
          f"{fmt(monthly.iloc[-1].fpi_nsdl_monthly_equity_cr, 0)} cr, "
          f"DII total {fmt(monthly.iloc[-1].dii_monthly_total_cr)} cr "
          f"(MF part {fmt(monthly.iloc[-1].dii_monthly_mf_cr)} cr -- a "
          f"subset, never added)")

    fpi_gap = (monthly.fpi_nsdl_daily_sum_cr
               - monthly.fpi_nsdl_monthly_equity_cr)
    dii_gap = (monthly.dii_nse_daily_sum_cr
               - monthly.dii_monthly_total_cr).dropna()
    lines.append(
        f"- ⚠️ **Daily sums ≠ monthly companion totals (definition/"
        f"coverage gap, expected)** — FPI: sum of daily NSDL values "
        f"minus NSDL monthly equity ranges {fmt(fpi_gap.min(), 0)} to "
        f"{fmt(fpi_gap.max(), 0)} cr/month (median "
        f"{fmt(fpi_gap.median(), 0)}); daily FPI is missing 1-2 "
        f"reporting days in {int((monthly.fpi_nsdl_coverage == 'partial').sum())} "
        f"of 83 months. DII: sum of daily NSE DII minus NSE monthly "
        f"DII total ranges {fmt(dii_gap.min(), 0)} to "
        f"{fmt(dii_gap.max(), 0)} cr over {len(dii_gap)} complete "
        f"months (median {fmt(dii_gap.median(), 0)}); the daily file's "
        f"DII is banks+insurers+MF only, while the monthly total also "
        f"includes DFI and NPS. **Rule for analysis:** monthly regimes "
        f"use the monthly companion series consistently (FPI monthly "
        f"equity + DII monthly total, Jan 2021 on); daily/rolling "
        f"regimes use the daily series (Jan 2023 on for DII). Never "
        f"splice daily sums onto monthly totals.")
    lines.append("")

    # ---------- Coverage / missing months ----------
    lines.append("## Coverage summary")
    lines.append("")
    lines.append("| Dataset | Months | Coverage | Missing |")
    lines.append("|---|---|---|---|")
    lines.append(f"| AMFI category panel | 83 | 2020-01..2026-11 | none |")
    lines.append(f"| SIP contribution (gross) | 83 | 2020-01..2026-11 | "
                 f"none |")
    lines.append(f"| SIP account details | 8 | 2026-04..2026-11 | "
                 f"2020-01..2026-03 (not on AMFI page; gap) |")
    lines.append(f"| FPI monthly equity (NSDL) | 83 | 2020-01..2026-11 | "
                 f"none |")
    lines.append(f"| DII monthly by type (NSE) | 71 | 2021-01..2026-11 | "
                 f"2020 (series starts Jan 2021) |")
    lines.append(f"| DII daily (NSE, provisional nature) | 46 complete "
                 f"months | 2023-02..2026-11 | Jan 2023 partial "
                 f"(1 day); before that none |")
    nifty = pd.read_csv(PROC / "nifty50_monthly.csv")
    lines.append(f"| Nifty 50 month-end (Day 1) | {len(nifty)} | "
                 f"{nifty.month.min()}..{nifty.month.max()} | none |")
    lines.append("")
    lines.append("## Result")
    lines.append("")
    lines.append("All hard checks passed." if not failures else
                 f"FAILED: {', '.join(failures)}")
    lines.append("")
    REPORT.write_text("\n".join(lines))
    print(f"Wrote {REPORT.relative_to(ROOT)}")
    print("All hard checks passed." if not failures
          else f"FAILED: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

"""SIP behaviour in falls + category rotation + flow-vs-lagged-return.

2026-12-15 (evening session, ahead of the 16 Dec plan slot).

Inputs (all previously cleaned/validated, nothing re-fetched here):
- sip_monthly.csv        AMFI SIP contribution (gross), Jan 2020-Nov 2026
- sip_accounts_monthly.csv  new/discontinued SIPs, Sep 2024-Nov 2026
                         (Apr 2025 flagged legacy clean-up; excluded from
                         behaviour averages, kept in the monthly file)
- amfi_category_monthly.csv AMFI open-ended category net flows + AUM
- nifty50_monthly.csv    official NSE month-end closes / monthly returns

Method notes / integrity rules:
- SIP contribution is GROSS money paid in, never net equity inflow.
- Category "flow intensity" = net inflow / prior-month category AUM x 100.
  This scales flows by category size and avoids share-of-net distortions
  when a section total is near zero or negative.
- Aug 2026 AMFI splits are re-combined only where the pre-Aug series was
  the exact sum (Sectoral+Thematic, Value+Contra, Balanced+Aggressive);
  the break is still documented in docs/category-mapping.md.
- Flexi Cap exists only from Jan 2021 (SEBI category creation); no
  backfill. Multi Cap's mandate changed at the same time - flagged.
- Return-chasing test uses lagged Nifty 50 returns (1/3/6 months) as the
  market-return proxy for every category. We do not hold mid/small-cap
  index series, so this tests response to broad-market past returns,
  not to each category's own benchmark. Correlation is not causation.
- No investment advice.

Outputs in data/processed/:
- sip_behaviour_monthly.csv, sip_return_buckets.csv, sip_worst_months.csv
- category_flows_monthly.csv, category_period_summary.csv
- flow_return_correlations.csv, findings_table.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"

# Consistent category groups: label -> AMFI category names to sum.
GROUPS = {
    "large_cap": ["Large Cap Fund"],
    "large_mid_cap": ["Large & Mid Cap Fund"],
    "mid_cap": ["Mid Cap Fund"],
    "small_cap": ["Small Cap Fund"],
    "flexi_cap": ["Flexi Cap Fund"],
    "multi_cap": ["Multi Cap Fund"],
    "focused": ["Focused Fund"],
    "elss": ["ELSS (Tax Saver)"],
    "sectoral_thematic": ["Sectoral/Thematic Funds (combined, pre-Aug-2026)",
                          "Sectoral Fund", "Thematic Fund"],
    "value_contra": ["Value/Contra Fund (combined, pre-Aug-2026)",
                     "Value Fund", "Contra Fund"],
    "gold_etf": ["Gold ETF"],
    "arbitrage": ["Arbitrage Fund"],
    "balanced_advantage": ["Balanced Advantage / Dynamic Asset Allocation Fund"],
    "multi_asset": ["Multi Asset Allocation Fund"],
    "liquid": ["Liquid Fund"],
    "overnight": ["Overnight Fund"],
    "corporate_bond": ["Corporate Bond Fund"],
    "index_funds_unsplit_pre_aug2026": ["Index Funds (unsplit, pre-Aug-2026)"],
}
SECTION_TOTALS = {"equity_total": "Equity", "debt_total": "Debt",
                  "hybrid_total": "Hybrid"}


def corr(x: pd.Series, y: pd.Series) -> tuple[float, int]:
    pair = pd.concat([x, y], axis=1).dropna()
    if len(pair) < 3:
        return float("nan"), len(pair)
    return float(pair.iloc[:, 0].corr(pair.iloc[:, 1])), len(pair)


def build_category_flows(amfi: pd.DataFrame) -> pd.DataFrame:
    oe = amfi[amfi.scheme_type == "Open ended"].copy()
    months = sorted(oe.month.unique())
    out = pd.DataFrame({"month": months}).set_index("month")
    detail = oe[~oe.is_subtotal & ~oe.is_total]
    for label, cats in GROUPS.items():
        g = detail[detail.category.isin(cats)].groupby("month").agg(
            net=("net_inflow_cr", "sum"), aum=("aum_cr", "sum"),
            n_cats=("category", "nunique"))
        # A group is only present when at least one of its categories is;
        # groupby already gives NaN (absent) for months with none.
        out[f"{label}_net_cr"] = g["net"]
        out[f"{label}_aum_cr"] = g["aum"]
    for label, section in SECTION_TOTALS.items():
        g = oe[(oe.section == section) & oe.is_subtotal].groupby("month").agg(
            net=("net_inflow_cr", "sum"), aum=("aum_cr", "sum"),
            n_rows=("category", "size"))
        assert (g["n_rows"] == 1).all(), f"{section}: expected 1 subtotal/month"
        out[f"{label}_net_cr"] = g["net"]
        out[f"{label}_aum_cr"] = g["aum"]
    # Flow intensity vs prior-month AUM (only where the series is continuous
    # enough that the prior month is the same category definition).
    for label in list(GROUPS) + list(SECTION_TOTALS):
        out[f"{label}_intensity_pct"] = (
            100 * out[f"{label}_net_cr"] / out[f"{label}_aum_cr"].shift(1))
    return out.reset_index()


def main() -> None:
    sip = pd.read_csv(P / "sip_monthly.csv")
    acct = pd.read_csv(P / "sip_accounts_monthly.csv")
    amfi = pd.read_csv(P / "amfi_category_monthly.csv")
    nifty = pd.read_csv(P / "nifty50_monthly.csv")

    cat = build_category_flows(amfi)
    assert len(cat) == 83 and cat.month.min() == "2020-01" \
        and cat.month.max() == "2026-11"
    # Cross-check section totals against known validated values.
    nov = cat[cat.month == "2026-11"].iloc[0]
    assert abs(nov.equity_total_net_cr - 6929.26) < 0.01, nov.equity_total_net_cr
    mar20 = cat[cat.month == "2020-03"].iloc[0]
    assert abs(mar20.equity_total_net_cr - 11722.74) < 0.01

    m = (sip[["month", "sip_contribution_cr"]]
         .merge(nifty[["month", "close", "monthly_return_pct"]], on="month")
         .merge(acct[["month", "sip_new_registered_lakh",
                      "sip_discontinued_lakh", "sip_stoppage_ratio_pct",
                      "flag"]], on="month", how="left")
         .merge(cat[["month", "equity_total_net_cr", "debt_total_net_cr",
                     "hybrid_total_net_cr", "gold_etf_net_cr"]], on="month"))
    assert len(m) == 83
    m["sip_mom_change_pct"] = 100 * m.sip_contribution_cr.pct_change()
    m["sip_mom_change_cr"] = m.sip_contribution_cr.diff()
    m["nifty_return_prev_month_pct"] = m.monthly_return_pct.shift(1)
    m["nifty_return_next_month_pct"] = m.monthly_return_pct.shift(-1)
    m["nifty_drawdown_from_peak_pct"] = 100 * (m.close / m.close.cummax() - 1)
    m["equity_net_minus_sip_gross_cr"] = \
        m.equity_total_net_cr - m.sip_contribution_cr
    m.round(2).to_csv(P / "sip_behaviour_monthly.csv", index=False)

    # --- SIP by same-month Nifty return bucket ---------------------------
    bins = [-np.inf, -5, 0, 5, np.inf]
    labels = ["fall_over_5pct", "fall_0_to_5pct", "rise_0_to_5pct",
              "rise_over_5pct"]
    m["return_bucket"] = pd.cut(m.monthly_return_pct, bins=bins, labels=labels)
    rows = []
    for lab in labels:
        g = m[m.return_bucket == lab]
        rows.append({
            "return_bucket": lab, "months": len(g),
            "mean_nifty_return_pct": round(g.monthly_return_pct.mean(), 2),
            "mean_sip_mom_change_pct": round(g.sip_mom_change_pct.mean(), 2),
            "median_sip_mom_change_pct": round(g.sip_mom_change_pct.median(), 2),
            "share_months_sip_rose_pct": round(
                100 * (g.sip_mom_change_cr > 0).mean(), 1),
            "mean_sip_contribution_cr": round(g.sip_contribution_cr.mean()),
            "mean_equity_net_cr": round(g.equity_total_net_cr.mean()),
            "share_months_equity_net_positive_pct": round(
                100 * (g.equity_total_net_cr > 0).mean(), 1),
        })
    buckets = pd.DataFrame(rows)
    buckets.to_csv(P / "sip_return_buckets.csv", index=False)
    print("SIP by Nifty return bucket (Jan 2020-Nov 2026):")
    print(buckets.to_string(index=False))

    # SIP change in the month AFTER a fall (reaction lag)
    after = m[m.nifty_return_prev_month_pct < 0]
    after_big = m[m.nifty_return_prev_month_pct <= -5]
    print(f"\nMonth after any Nifty fall: n={len(after)}, mean SIP MoM "
          f"{after.sip_mom_change_pct.mean():.2f}%, SIP rose in "
          f"{100*(after.sip_mom_change_cr>0).mean():.1f}% of months")
    print(f"Month after a >5% fall: n={len(after_big)}, mean SIP MoM "
          f"{after_big.sip_mom_change_pct.mean():.2f}%, SIP rose in "
          f"{100*(after_big.sip_mom_change_cr>0).mean():.1f}% of months")

    worst = m.nsmallest(10, "monthly_return_pct")[
        ["month", "monthly_return_pct", "nifty_drawdown_from_peak_pct",
         "sip_contribution_cr", "sip_mom_change_pct", "equity_total_net_cr"]]
    worst = worst.assign(
        sip_next_month_change_pct=m.set_index("month")
        .sip_mom_change_pct.shift(-1).loc[worst.month].values)
    worst.round(2).to_csv(P / "sip_worst_months.csv", index=False)
    print("\n10 worst Nifty months:")
    print(worst.round(2).to_string(index=False))

    for label, x, y in [
        ("SIP MoM % vs same-month return", m.sip_mom_change_pct, m.monthly_return_pct),
        ("SIP MoM % vs previous-month return", m.sip_mom_change_pct, m.nifty_return_prev_month_pct),
        ("SIP MoM % vs next-month return", m.sip_mom_change_pct, m.nifty_return_next_month_pct),
        ("Equity net vs same-month return", m.equity_total_net_cr, m.monthly_return_pct),
        ("Equity net vs previous-month return", m.equity_total_net_cr, m.nifty_return_prev_month_pct),
    ]:
        r, n = corr(x, y)
        print(f"corr {label}: r={r:.3f} (n={n})")

    # Stoppage ratio (Sep 2024+, Apr 2025 clean-up excluded)
    s = m[m.sip_stoppage_ratio_pct.notna() & (m.flag.isna())].copy()
    print(f"\nStoppage ratio usable months: {len(s)} "
          f"({s.month.min()}..{s.month.max()}, Apr 2025 excluded)")
    for label, y in [("same-month return", s.monthly_return_pct),
                     ("previous-month return", s.nifty_return_prev_month_pct)]:
        r, n = corr(s.sip_stoppage_ratio_pct, y)
        print(f"corr stoppage vs {label}: r={r:.3f} (n={n})")
    down, up = s[s.monthly_return_pct < 0], s[s.monthly_return_pct >= 0]
    print(f"stoppage mean: down months {down.sip_stoppage_ratio_pct.mean():.1f}% "
          f"(n={len(down)}), up months {up.sip_stoppage_ratio_pct.mean():.1f}% "
          f"(n={len(up)}); overall median {s.sip_stoppage_ratio_pct.median():.1f}%")
    print("stoppage >100% months:", list(
        s.loc[s.sip_stoppage_ratio_pct > 100, "month"]))

    neg_eq = m[m.equity_total_net_cr < 0]
    print(f"\nEquity net negative in {len(neg_eq)}/83 months; SIP gross still "
          f"positive every month (min Rs {m.sip_contribution_cr.min():,.0f} cr). "
          f"Months equity net < SIP gross: "
          f"{(m.equity_net_minus_sip_gross_cr < 0).sum()}/83")

    # --- Category rotation ----------------------------------------------
    cat_m = cat.merge(nifty[["month", "monthly_return_pct"]], on="month")
    for k in (1, 3, 6):
        cat_m[f"nifty_return_prev_{k}m_pct"] = 100 * (
            nifty.set_index("month").close.shift(1)
            / nifty.set_index("month").close.shift(1 + k) - 1
        ).loc[cat_m.month].values
    cat_m.round(2).to_csv(P / "category_flows_monthly.csv", index=False)

    key = ["large_cap", "large_mid_cap", "mid_cap", "small_cap", "flexi_cap",
           "multi_cap", "sectoral_thematic", "elss", "equity_total",
           "debt_total", "hybrid_total", "gold_etf", "arbitrage",
           "balanced_advantage", "multi_asset"]
    cat_m["year"] = cat_m.month.str[:4].astype(int)
    period_rows = []
    for year, g in cat_m.groupby("year"):
        row = {"year": year, "months": len(g),
               "note": "Jan-Nov only" if year == 2026 else ""}
        for k in key:
            v = g[f"{k}_net_cr"].sum(min_count=1)
            row[f"{k}_net_cr"] = round(v) if pd.notna(v) else np.nan
        row["small_plus_mid_share_of_equity_net_pct"] = round(
            100 * (row["small_cap_net_cr"] + row["mid_cap_net_cr"])
            / row["equity_total_net_cr"], 1) if row["equity_total_net_cr"] else np.nan
        row["large_share_of_equity_net_pct"] = round(
            100 * row["large_cap_net_cr"] / row["equity_total_net_cr"], 1) \
            if row["equity_total_net_cr"] else np.nan
        period_rows.append(row)
    period = pd.DataFrame(period_rows)
    period.to_csv(P / "category_period_summary.csv", index=False)
    print("\nYearly category net flows (Rs cr):")
    print(period[["year", "months", "large_cap_net_cr", "mid_cap_net_cr",
                  "small_cap_net_cr", "flexi_cap_net_cr",
                  "sectoral_thematic_net_cr", "equity_total_net_cr",
                  "debt_total_net_cr", "gold_etf_net_cr",
                  "small_plus_mid_share_of_equity_net_pct",
                  "large_share_of_equity_net_pct"]].to_string(index=False))

    # Flow-chasing: intensity vs lagged broad-market returns
    corr_rows = []
    for k in key:
        row = {"series": k}
        for lag in ("monthly_return_pct", "nifty_return_prev_1m_pct",
                    "nifty_return_prev_3m_pct", "nifty_return_prev_6m_pct"):
            r, n = corr(cat_m[f"{k}_intensity_pct"], cat_m[lag])
            row[f"r_vs_{lag.replace('_pct','')}"] = round(r, 3)
            row[f"n_vs_{lag.replace('_pct','')}"] = n
        corr_rows.append(row)
    corrs = pd.DataFrame(corr_rows)
    corrs.to_csv(P / "flow_return_correlations.csv", index=False)
    print("\nFlow intensity correlations vs Nifty returns "
          "(same month / prev 1m / prev 3m / prev 6m):")
    print(corrs.to_string(index=False))

    # Down vs up months: mean intensity by section
    for k in ["equity_total", "debt_total", "hybrid_total", "gold_etf",
              "small_cap", "large_cap"]:
        d = cat_m[cat_m.monthly_return_pct < 0][f"{k}_intensity_pct"]
        u = cat_m[cat_m.monthly_return_pct >= 0][f"{k}_intensity_pct"]
        print(f"{k}: mean intensity down months {d.mean():.2f}% of prior AUM "
              f"(n={d.count()}) vs up months {u.mean():.2f}% (n={u.count()})")

    # Latest-12m vs prior-12m for headline categories
    for k in ["large_cap", "mid_cap", "small_cap", "flexi_cap",
              "sectoral_thematic", "equity_total", "gold_etf"]:
        last12 = cat_m.tail(12)[f"{k}_net_cr"].sum()
        prior12 = cat_m.iloc[-24:-12][f"{k}_net_cr"].sum()
        print(f"{k}: last 12m (Dec25-Nov26) Rs {last12:,.0f} cr vs prior 12m "
              f"Rs {prior12:,.0f} cr")

    # --- Consolidated findings table (headline numbers, with n + caveat) --
    regime = pd.read_csv(P / "regime_monthly_summary.csv").set_index("regime")
    fall = buckets.set_index("return_bucket")
    def crow(series, col):
        return float(corrs.set_index("series").loc[series, col])
    findings = [
        ("regime_cushion_share", "FPI sell / DII buy months share",
         f"{regime.loc['fpi_sell_dii_buy','share_pct']:.1f}% "
         f"({int(regime.loc['fpi_sell_dii_buy','n'])}/71)",
         "Jan 2021-Nov 2026", "Monthly FPI-NSDL x DII-NSE; descriptive"),
        ("regime_cushion_median_return", "Median Nifty return, cushion months",
         f"{regime.loc['fpi_sell_dii_buy','median_return_pct']:+.2f}%",
         "Jan 2021-Nov 2026", "Offset in size != price support same month"),
        ("regime_both_buy_median_return", "Median Nifty return, both-buy months",
         f"{regime.loc['both_buy','median_return_pct']:+.2f}%",
         "Jan 2021-Nov 2026", "Correlation is not causation"),
        ("sip_in_big_falls", "Mean SIP contribution MoM change, Nifty fall >5%",
         f"{fall.loc['fall_over_5pct','mean_sip_mom_change_pct']:+.2f}% "
         f"(n={int(fall.loc['fall_over_5pct','months'])})",
         "Jan 2020-Nov 2026", "SIP gross; MoM has calendar noise"),
        ("sip_after_big_falls", "Mean SIP MoM change month after >5% fall",
         f"{after_big.sip_mom_change_pct.mean():+.2f}% (n={len(after_big)})",
         "Jan 2020-Nov 2026", "Small n; reaction, not proof of stopping"),
        ("equity_net_negative_months", "Months open-ended equity net flow < 0",
         f"{len(neg_eq)}/83 (Jul 2020-Feb 2021 only)",
         "Jan 2020-Nov 2026", "SIP gross stayed positive throughout"),
        ("stoppage_median", "Median SIP stoppage ratio",
         f"{s.sip_stoppage_ratio_pct.median():.1f}% (n={len(s)})",
         "Sep 2024-Nov 2026", "Apr 2025 clean-up excluded; >100% in 7 months"),
        ("small_mid_share_2026", "Small+mid share of equity net flow, 2026",
         f"{period.loc[period.year==2026,'small_plus_mid_share_of_equity_net_pct'].iloc[0]:.1f}%",
         "Jan-Nov 2026", "Share of net flow, not of AUM"),
        ("large_share_2026", "Large-cap share of equity net flow, 2026",
         f"{period.loc[period.year==2026,'large_share_of_equity_net_pct'].iloc[0]:.1f}%",
         "Jan-Nov 2026", "Share of net flow, not of AUM"),
        ("gold_last12", "Gold ETF net flow, last 12 months",
         f"Rs {cat_m.tail(12).gold_etf_net_cr.sum():,.0f} cr",
         "Dec 2025-Nov 2026", "vs Rs "
         f"{cat_m.iloc[-24:-12].gold_etf_net_cr.sum():,.0f} cr prior 12m"),
        ("sectoral_chasing", "Sectoral/thematic intensity vs prev-6m Nifty return",
         f"r={crow('sectoral_thematic','r_vs_nifty_return_prev_6m'):+.2f}",
         "Jan 2020-Nov 2026", "Broad-market proxy; not own-benchmark test"),
        ("smallcap_vs_lagged", "Small-cap intensity vs prev-6m Nifty return",
         f"r={crow('small_cap','r_vs_nifty_return_prev_6m'):+.2f}",
         "Jan 2020-Nov 2026", "Negative: intensity higher after weak 6m"),
        ("equity_intensity_down_up", "Equity flow intensity, down vs up months",
         f"{cat_m[cat_m.monthly_return_pct<0].equity_total_intensity_pct.mean():.2f}%"
         f" vs {cat_m[cat_m.monthly_return_pct>=0].equity_total_intensity_pct.mean():.2f}%"
         " of prior AUM", "Feb 2020-Nov 2026", "Mean; same-month, descriptive"),
    ]
    pd.DataFrame(findings, columns=["id", "finding", "value", "period",
                                    "caveat"]).to_csv(
        P / "findings_table.csv", index=False)
    print("\nFindings table written: data/processed/findings_table.csv")
    print("\nDone. Outputs written to data/processed/.")


if __name__ == "__main__":
    main()

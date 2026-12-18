"""Final QA: verify every headline number quoted in README.md,
docs/write-up.md, docs/interview-notes.md and docs/findings.md against
the processed data in data/processed/ (independent recomputation where
practical, not just re-reading the summary tables).

Run after the full pipeline. Exits non-zero on any mismatch.
Money in Rs crore. DII includes MF (never added); SIP is gross;
correlation is not causation; no investment advice.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"
FAIL = []


def check(name, got, want, tol=0.01):
    ok = abs(float(got) - float(want)) <= tol
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got}, quoted {want}")
    if not ok:
        FAIL.append(name)


def check_eq(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r}, quoted {want!r}")
    if not ok:
        FAIL.append(name)


# --- coverage anchors -------------------------------------------------
amfi = pd.read_csv(P / "amfi_category_monthly.csv")
sip = pd.read_csv(P / "sip_monthly.csv").set_index("month")
reg = pd.read_csv(P / "regime_monthly.csv")
daily = pd.read_csv(P / "fii_dii_daily_clean.csv")
check_eq("AMFI panel rows", len(amfi), 5111)
check_eq("AMFI months", amfi["month"].nunique(), 83)
check_eq("SIP months", len(sip), 83)
check("SIP Jan 2020 (cr)", sip.loc["2020-01", "sip_contribution_cr"], 8532)
check("SIP Nov 2026 (cr)", sip.loc["2026-11", "sip_contribution_cr"], 31965)
check_eq("regime months", len(reg), 71)
check_eq("daily flow rows", len(daily), 1717)

# --- regimes ----------------------------------------------------------
summ = pd.read_csv(P / "regime_monthly_summary.csv").set_index("regime")
for regime, n, share, mean, median, hit in [
    ("both_buy", 25, 35.2, 2.48, 2.17, 80.0),
    ("fpi_sell_dii_buy", 37, 52.1, -0.91, -0.41, 35.1),
    ("fpi_buy_dii_sell", 8, 11.3, 4.28, 3.52, 87.5),
    ("both_sell", 1, 1.4, 6.50, 6.50, 100.0),
]:
    r = summ.loc[regime]
    check_eq(f"{regime} n", int(r["n"]), n)
    check(f"{regime} share %", r["share_pct"], share, 0.05)
    check(f"{regime} mean return %", r["mean_return_pct"], mean, 0.005)
    check(f"{regime} median return %", r["median_return_pct"], median, 0.005)
    check(f"{regime} hit rate %", r["hit_rate_pct"], hit, 0.05)

# independent recomputation from regime_monthly
cush = reg[reg["regime"] == "fpi_sell_dii_buy"]
check("cushion median return (recomputed)",
      cush["monthly_return_pct"].median(), -0.41, 0.005)
check("cushion median DII/|FPI| offset (recomputed)",
      (cush["dii_monthly_total_cr"] / cush["fpi_nsdl_monthly_equity_cr"].abs()).median(), 1.48, 0.005)
fbs = reg[(reg["regime"] == "fpi_buy_dii_sell") & (reg["month"] != "2026-11")]
check("FPI-buy/DII-sell mean excl Nov 2026", fbs["monthly_return_pct"].mean(), 2.97, 0.005)
check("FPI-buy/DII-sell median excl Nov 2026", fbs["monthly_return_pct"].median(), 3.50, 0.005)
mar26 = reg.set_index("month").loc["2026-03"]
check("Mar 2026 FPI (cr)", mar26["fpi_nsdl_monthly_equity_cr"], -117775, 1)
check("Mar 2026 DII (cr)", mar26["dii_monthly_total_cr"], 126462, 1)
check("Mar 2026 Nifty %", mar26["monthly_return_pct"], -11.31, 0.005)
nov26 = reg.set_index("month").loc["2026-11"]
check("Nov 2026 FPI (cr)", nov26["fpi_nsdl_monthly_equity_cr"], 156489, 1)
check("Nov 2026 DII (cr)", nov26["dii_monthly_total_cr"], -57114, 1)
check("Nov 2026 Nifty %", nov26["monthly_return_pct"], 13.44, 0.005)
check("corr FPI vs same-month return",
      reg["fpi_nsdl_monthly_equity_cr"].corr(reg["monthly_return_pct"]), 0.62, 0.005)
check("corr DII vs same-month return",
      reg["dii_monthly_total_cr"].corr(reg["monthly_return_pct"]), -0.60, 0.005)
check("corr combined vs same-month return",
      reg["combined_cr"].corr(reg["monthly_return_pct"]), 0.27, 0.005)
nxt = reg["monthly_return_pct"].shift(-1)
check("corr FPI vs next-month return", reg["fpi_nsdl_monthly_equity_cr"].corr(nxt), -0.18, 0.005)
check("corr DII vs next-month return", reg["dii_monthly_total_cr"].corr(nxt), 0.03, 0.005)
y26 = reg[reg["month"].str.startswith("2026")]
check("2026 Jan-Oct FPI (cr)", y26[y26["month"] <= "2026-10"]["fpi_nsdl_monthly_equity_cr"].sum(), -295145, 2)
check("2026 Jan-Oct DII (cr)", y26[y26["month"] <= "2026-10"]["dii_monthly_total_cr"].sum(), 572862, 2)
check("2026 Jan-Nov FPI (cr)", y26["fpi_nsdl_monthly_equity_cr"].sum(), -138656, 2)
monthly = pd.read_csv(P / "fii_dii_monthly.csv").set_index("month")
check("Nov 2020 FPI (cr, prior record)",
      monthly.loc["2020-11", "fpi_nsdl_monthly_equity_cr"], 60358, 2)

# daily rolling regimes
dsumm = pd.read_csv(P / "regime_daily_summary.csv").set_index("regime")
check_eq("daily sessions with forward return", int(dsumm["n"].sum()), 462)
check_eq("daily classified sessions",
         len(pd.read_csv(P / "regime_daily_rolling.csv")), 482)
for regime, n, share, mean, median, hit in [
    ("both_buy", 186, 40.3, 0.36, 0.19, 51.6),
    ("fpi_sell_dii_buy", 228, 49.4, 1.60, 0.91, 61.8),
    ("fpi_buy_dii_sell", 48, 10.4, 3.56, 2.94, 87.5),
]:
    r = dsumm.loc[regime]
    check_eq(f"daily {regime} n", int(r["n"]), n)
    check(f"daily {regime} share %", r["share_pct"], share, 0.05)
    check(f"daily {regime} mean fwd %", r["mean_return_pct"], mean, 0.005)
    check(f"daily {regime} median fwd %", r["median_return_pct"], median, 0.005)
    check(f"daily {regime} hit %", r["hit_rate_pct"], hit, 0.05)

# --- SIP behaviour ----------------------------------------------------
beh = pd.read_csv(P / "sip_behaviour_monthly.csv")
buckets = pd.read_csv(P / "sip_return_buckets.csv").set_index("return_bucket")
for b, n, mean, median, rose, eqpos in [
    ("fall_over_5pct", 6, 1.87, 1.05, 66.7, 100.0),
    ("fall_0_to_5pct", 29, 0.91, 0.53, 48.3, 93.1),
    ("rise_0_to_5pct", 32, 3.14, 2.42, 84.4, 93.8),
    ("rise_over_5pct", 16, 0.19, -0.44, 43.8, 75.0),
]:
    r = buckets.loc[b]
    check_eq(f"bucket {b} months", int(r["months"]), n)
    check(f"bucket {b} mean SIP MoM %", r["mean_sip_mom_change_pct"], mean, 0.005)
    check(f"bucket {b} median SIP MoM %", r["median_sip_mom_change_pct"], median, 0.005)
    check(f"bucket {b} SIP rose %", r["share_months_sip_rose_pct"], rose, 0.05)
    check(f"bucket {b} equity net positive %",
          r["share_months_equity_net_positive_pct"], eqpos, 0.05)
beh["sip_next_month_change_pct"] = beh["sip_mom_change_pct"].shift(-1)
big = beh[beh["monthly_return_pct"] < -5]
check_eq("months Nifty fell >5%", len(big), 6)
# unrounded from SIP levels (the behaviour CSV rounds MoM to 2dp)
sip_mom = sip["sip_contribution_cr"].pct_change() * 100
check("mean SIP MoM after >5% fall %",
      sip_mom.shift(-1).reindex(big["month"]).mean(), -0.98, 0.005)
check_eq("SIP rose month after >5% fall (of 6)",
         int((big["sip_next_month_change_pct"] > 0).sum()), 1)
check("corr SIP MoM vs prev-month return",
      beh["sip_mom_change_pct"].corr(beh["monthly_return_pct"].shift(1)), 0.30, 0.005)
check("corr SIP MoM vs same-month return",
      beh["sip_mom_change_pct"].corr(beh["monthly_return_pct"]), -0.09, 0.005)
neg = beh[beh["equity_total_net_cr"] < 0]["month"].tolist()
check_eq("equity-net-negative months", neg,
         ["2020-07", "2020-08", "2020-09", "2020-10",
          "2020-11", "2020-12", "2021-01", "2021-02"])
check_eq("months equity net < SIP gross",
         int((beh["equity_total_net_cr"] < beh["sip_contribution_cr"]).sum()), 45)
check("corr equity net vs same-month return",
      beh["equity_total_net_cr"].corr(beh["monthly_return_pct"]), -0.29, 0.005)
check("corr equity net vs prev-month return",
      beh["equity_total_net_cr"].corr(beh["monthly_return_pct"].shift(1)), -0.25, 0.005)

acct = pd.read_csv(P / "sip_accounts_monthly.csv")
usable = acct[acct["month"] != "2025-04"].merge(
    beh[["month", "monthly_return_pct"]], on="month")
check_eq("stoppage usable months", len(usable), 26)
check("stoppage median %", usable["sip_stoppage_ratio_pct"].median(), 80.1, 0.05)
check_eq("stoppage >100% months",
         int((usable["sip_stoppage_ratio_pct"] > 100).sum()), 7)
check("stoppage mean, down months %",
      usable.loc[usable["monthly_return_pct"] < 0, "sip_stoppage_ratio_pct"].mean(),
      84.6, 0.05)
check("stoppage mean, up months %",
      usable.loc[usable["monthly_return_pct"] >= 0, "sip_stoppage_ratio_pct"].mean(),
      88.2, 0.05)
prev_ret = beh.set_index("month")["monthly_return_pct"].shift(1)
check("corr stoppage vs prev-month return",
      usable.set_index("month")["sip_stoppage_ratio_pct"].corr(prev_ret),
      -0.42, 0.005)
check("Apr 2025 stoppage % (clean-up)",
      acct.set_index("month").loc["2025-04", "sip_stoppage_ratio_pct"], 352.8, 0.05)

# --- category rotation --------------------------------------------------
period = pd.read_csv(P / "category_period_summary.csv")
yearly = period.set_index(period["year"].astype(str))
for yr, large, mid, small, flexi, sect, eq, gold in [
    ("2020", -2356, 538, 1386, None, 8296, 9102, 6631),
    ("2021", 2827, 10588, 3804, 17882, 25538, 96676, 4814),
    ("2022", 13673, 20550, 19795, 21997, 20864, 161044, 459),
    ("2023", -2968, 22913, 41035, 11618, 30841, 161578, 2920),
    ("2024", 19415, 34303, 34223, 40961, 155743, 394260, 11226),
    ("2025", 25483, 49939, 52321, 80979, 38145, 350152, 42961),
    ("2026", 9201, 59989, 66965, 69778, 16531, 313034, 58476),
]:
    r = yearly.loc[yr]
    for col, want in [("large_cap_net_cr", large), ("mid_cap_net_cr", mid),
                      ("small_cap_net_cr", small), ("flexi_cap_net_cr", flexi),
                      ("sectoral_thematic_net_cr", sect),
                      ("equity_total_net_cr", eq), ("gold_etf_net_cr", gold)]:
        if want is not None:
            check(f"{yr} {col}", r[col], want, 1)
check("small+mid share 2026 %",
      yearly.loc["2026", "small_plus_mid_share_of_equity_net_pct"], 40.6, 0.05)
check("large share 2026 %",
      yearly.loc["2026", "large_share_of_equity_net_pct"], 2.9, 0.05)
check("small+mid share 2023 %",
      yearly.loc["2023", "small_plus_mid_share_of_equity_net_pct"], 39.6, 0.05)
check("small+mid share 2021 %",
      yearly.loc["2021", "small_plus_mid_share_of_equity_net_pct"], 14.9, 0.05)
check("sectoral share of equity net 2024 %",
      yearly.loc["2024", "sectoral_thematic_net_cr"]
      / yearly.loc["2024", "equity_total_net_cr"] * 100, 39.5, 0.05)

cat = pd.read_csv(P / "category_flows_monthly.csv").set_index("month")
last12, prior12 = cat.iloc[-12:], cat.iloc[-24:-12]
for col, want_last, want_prior in [
    ("small_cap_net_cr", 70789, None), ("mid_cap_net_cr", 64165, None),
    ("large_cap_net_cr", 10769, 25927), ("flexi_cap_net_cr", 79797, None),
    ("sectoral_thematic_net_cr", 17477, None),
    ("gold_etf_net_cr", 70123, 31955),
]:
    check(f"last12 {col}", last12[col].sum(), want_last, 1)
    if want_prior is not None:
        check(f"prior12 {col}", prior12[col].sum(), want_prior, 1)

corrs = pd.read_csv(P / "flow_return_correlations.csv").set_index("series")
for series, same, p1, p3, p6 in [
    ("equity_total", -0.36, -0.35, -0.35, -0.23),
    ("large_cap", -0.40, -0.43, -0.48, -0.29),
    ("mid_cap", -0.39, -0.36, -0.42, -0.36),
    ("small_cap", -0.18, -0.25, -0.40, -0.52),
    ("flexi_cap", -0.21, -0.05, -0.24, -0.16),
    ("sectoral_thematic", -0.12, 0.08, 0.23, 0.46),
    ("gold_etf", -0.04, -0.01, 0.02, 0.04),
]:
    r = corrs.loc[series]
    check(f"{series} r same-month", r["r_vs_monthly_return"], same, 0.006)
    check(f"{series} r prev-1m", r["r_vs_nifty_return_prev_1m"], p1, 0.006)
    check(f"{series} r prev-3m", r["r_vs_nifty_return_prev_3m"], p3, 0.006)
    check(f"{series} r prev-6m", r["r_vs_nifty_return_prev_6m"], p6, 0.006)

# --- cross-checks + findings table --------------------------------------
cc = pd.read_csv(P / "cross_check_results.csv")
check_eq("cross-check rows", len(cc), 11)
check_eq("cross-check exact matches",
         int((cc["verdict"] == "exact match").sum()), 7)
ft = pd.read_csv(P / "findings_table.csv")
check_eq("findings table rows", len(ft), 13)

# --- internal markdown links resolve ------------------------------------
link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
bad = []
for md in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
    for target in link_re.findall(md.read_text()):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        if not (md.parent / target.split("#")[0]).resolve().exists():
            bad.append(f"{md.name} -> {target}")
check_eq("broken internal links", bad, [])

print()
if FAIL:
    print(f"QA FAILED: {len(FAIL)} check(s): {FAIL}")
    sys.exit(1)
print("QA PASSED: all quoted headline numbers match processed data.")

"""Charts + static dashboard for Who Moves Indian Markets?

Reads only data/processed/*.csv (built by the analysis scripts) and writes:
  outputs/01..07_*.png/.svg     publication charts (matplotlib)
  outputs/dashboard.html        self-contained interactive dashboard (plotly)

Integrity: monthly regimes use monthly companions (FPI-NSDL x DII-NSE,
Jan 2021+); daily rolling uses the daily series (DII Jan 2023+); the two
are never spliced. SIP contribution is gross. DII includes mutual funds,
so MF flows are never added to DII flows. Descriptive only, no advice.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

INK, MUTED = "#1a2332", "#5b6b7f"
FPI_C, DII_C, NIFTY_C = "#c0392b", "#1f7a5c", "#2456a6"
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "text.color": INK, "axes.edgecolor": "#c9d2dd",
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": "#e6ebf1", "grid.linewidth": 0.7,
    "font.size": 10, "axes.titlesize": 13, "axes.titleweight": "bold",
    "figure.dpi": 150,
})
SRC = "Sources: AMFI, NSDL/NSE via fii.markets, NSE archives. Descriptive, not investment advice."


def finish(fig, name, note):
    fig.text(0.01, 0.005, note, fontsize=7.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / name, bbox_inches="tight")
    fig.savefig(OUT / name.replace(".png", ".svg"), bbox_inches="tight")
    plt.close(fig)
    print("wrote", name, "+ .svg")


def cr(x, _=None):
    return f"{x:,.0f}"


reg = pd.read_csv(PROC / "regime_monthly.csv", parse_dates=["month"])
summ = pd.read_csv(PROC / "regime_monthly_summary.csv")
sip = pd.read_csv(PROC / "sip_behaviour_monthly.csv", parse_dates=["month"])
cats = pd.read_csv(PROC / "category_flows_monthly.csv", parse_dates=["month"])
corr = pd.read_csv(PROC / "flow_return_correlations.csv")
roll = pd.read_csv(PROC / "regime_daily_rolling.csv", parse_dates=["date"])
findings = pd.read_csv(PROC / "findings_table.csv")

# --- sanity anchors against the findings table (fail loudly, never drift) ---
assert len(reg) == 71 and len(sip) == 83, (len(reg), len(sip))
cushion = summ.set_index("regime").loc["fpi_sell_dii_buy"]
assert int(cushion["n"]) == 37 and abs(cushion["median_return_pct"] - (-0.41)) < 0.01
nov26 = reg[reg.month == "2026-11-01"].iloc[0]
assert abs(nov26.fpi_nsdl_monthly_equity_cr - 156489) < 1, nov26

# 1 — Monthly FPI vs DII flows with Nifty
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True,
                              gridspec_kw={"height_ratios": [3, 2], "hspace": 0.08})
w = 11
ax.bar(reg.month - pd.Timedelta(days=w / 2), reg.fpi_nsdl_monthly_equity_cr,
       width=w, color=FPI_C, label="FPI equity net (NSDL, monthly)")
ax.bar(reg.month + pd.Timedelta(days=w / 2), reg.dii_monthly_total_cr,
       width=w, color=DII_C, label="DII total net (NSE by type, monthly)")
ax.axhline(0, color=INK, lw=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(cr))
ax.set_ylabel("₹ crore / month")
ax.set_title("Foreign vs domestic money, month by month (Jan 2021 – Nov 2026)", loc="left")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.annotate("Nov 2026: record FPI inflow\n+₹1,56,489 cr; DII −₹57,114 cr",
            xy=(nov26.month, 156489), xytext=(-190, -10),
            textcoords="offset points", fontsize=9, color=INK,
            arrowprops=dict(arrowstyle="->", color=MUTED))
ax2.plot(reg.month, reg.close, color=NIFTY_C, lw=1.8)
ax2.fill_between(reg.month, reg.close, reg.close.min() * 0.97,
                 color=NIFTY_C, alpha=0.08)
ax2.set_ylabel("Nifty 50 close")
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(cr))
finish(fig, "01_fpi_vs_dii_monthly.png",
       "Monthly companions only (FPI-NSDL x DII-NSE); DII includes mutual funds. " + SRC)

# 2 — Four regimes: outcomes
labels = {"both_buy": "Both buy", "fpi_sell_dii_buy": "FPI sell /\nDII buy (cushion)",
          "fpi_buy_dii_sell": "FPI buy /\nDII sell", "both_sell": "Both sell"}
order = ["both_buy", "fpi_sell_dii_buy", "fpi_buy_dii_sell", "both_sell"]
s = summ.set_index("regime").reindex(order)
fig, ax = plt.subplots(figsize=(9.5, 5.2))
x = range(len(order))
ax.bar([i - 0.2 for i in x], s.mean_return_pct, width=0.4, color=NIFTY_C, label="Mean Nifty return %")
ax.bar([i + 0.2 for i in x], s.median_return_pct, width=0.4, color="#8fb0dd", label="Median Nifty return %")
ax.axhline(0, color=INK, lw=0.8)
for i, r in enumerate(order):
    row = s.loc[r]
    top = max(row.mean_return_pct, row.median_return_pct)
    y = top + 0.25 if top >= 0 else min(row.mean_return_pct, row.median_return_pct) - 0.45
    ax.text(i, y, f"n={int(row.n)} · up {row.hit_rate_pct:.0f}% of months",
            ha="center", fontsize=9, color=INK)
ax.set_xticks(list(x), [labels[r] for r in order])
ax.set_ylabel("Nifty 50 monthly return (%)")
ax.set_title("The cushion is real in size, weak in price: four monthly regimes", loc="left")
ax.legend(frameon=False)
finish(fig, "02_regime_outcomes.png",
       "71 months, Jan 2021–Nov 2026. Same-month descriptive outcomes; correlation is not causation. " + SRC)

# 3 — SIP gross vs equity net, with falls shaded
fig, ax = plt.subplots(figsize=(11, 5.4))
ax.bar(sip.month, sip.equity_total_net_cr, width=22, color="#b9cbe4",
       label="Equity funds net inflow (AMFI, monthly)")
ax.plot(sip.month, sip.sip_contribution_cr, color=FPI_C, lw=2,
        label="SIP contribution (gross, all categories)")
falls = sip[sip.monthly_return_pct < -5]
for _, r in falls.iterrows():
    ax.axvspan(r.month - pd.Timedelta(days=15), r.month + pd.Timedelta(days=15),
               color="#f6d8d5", alpha=0.7, zorder=0)
ax.axhline(0, color=INK, lw=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(cr))
ax.set_ylabel("₹ crore / month")
ax.set_title("SIP money does not stop in the fall month (pink = Nifty down >5%)", loc="left")
ax.legend(frameon=False, fontsize=9)
finish(fig, "03_sip_vs_equity_net.png",
       "SIP is gross money paid in, not net equity buying — equity net was below SIP gross in 45 of 83 months. " + SRC)

# 4 — Stoppage ratio
acc = sip.dropna(subset=["sip_stoppage_ratio_pct"]).copy()
fig, ax = plt.subplots(figsize=(9.5, 4.8))
clean = acc[acc.flag.isna() | (acc.flag == "")]
ax.bar(clean.month, clean.sip_stoppage_ratio_pct, width=22, color=DII_C)
flagged = acc[~(acc.flag.isna() | (acc.flag == ""))]
ax.bar(flagged.month, flagged.sip_stoppage_ratio_pct, width=22, color="#d9a441",
       label="Apr 2025 legacy clean-up (flagged, excluded from median)")
ax.axhline(100, color=FPI_C, lw=1.2, ls="--")
ax.text(acc.month.iloc[0], 103, "100% = as many SIPs stopped as started",
        fontsize=9, color=FPI_C)
ax.set_ylabel("Stoppage ratio (%)")
ax.set_title("SIP stoppage ratio, Sep 2024 – Nov 2026 (median 80.1% excl. Apr 2025)", loc="left")
ax.legend(frameon=False, fontsize=9)
finish(fig, "04_sip_stoppage.png",
       "Discontinued / new SIPs. Apr–Nov 2026 official AMFI; Sep 2024–Mar 2026 cross-checked compilations (per-row sources in CSV). " + SRC)

# 5 — Category rotation by year
cats["year"] = cats.month.dt.year
groups = {"Large-cap": ["large_cap_net_cr"], "Mid + small-cap": ["mid_cap_net_cr", "small_cap_net_cr"],
          "Sectoral/thematic": ["sectoral_thematic_net_cr"], "Gold ETF": ["gold_etf_net_cr"]}
yearly = pd.DataFrame({k: cats.groupby("year")[v].sum().sum(axis=1) for k, v in groups.items()})
fig, ax = plt.subplots(figsize=(10, 5.4))
colors = ["#2456a6", "#1f7a5c", "#c0392b", "#d9a441"]
for (col, c) in zip(yearly.columns, colors):
    ax.bar(yearly.index + (list(yearly.columns).index(col) - 1.5) * 0.2,
           yearly[col], width=0.2, color=c, label=col)
ax.axhline(0, color=INK, lw=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(cr))
ax.set_ylabel("Net inflow, ₹ crore / year")
ax.set_xticks(yearly.index, [f"{y}\n(Jan–Nov)" if y == 2026 else str(y) for y in yearly.index])
ax.set_title("Where the money rotated: mid/small and gold up, thematic faded", loc="left")
ax.legend(frameon=False, ncol=4, fontsize=9)
finish(fig, "05_category_rotation.png",
       "AMFI category net flows summed by calendar year; 2026 is Jan–Nov only. " + SRC)

# 6 — Do flows chase past returns?
nice = {"large_cap": "Large-cap", "large_mid_cap": "Large & mid", "mid_cap": "Mid-cap",
        "small_cap": "Small-cap", "flexi_cap": "Flexi-cap", "sectoral_thematic": "Sectoral/thematic",
        "gold_etf": "Gold ETF", "equity_total": "Equity total", "sip_contribution": "SIP (gross)"}
c = corr[corr.series.isin(nice)].copy()
c["label"] = c.series.map(nice)
c = c.sort_values("r_vs_nifty_return_prev_6m")
fig, ax = plt.subplots(figsize=(9.5, 5))
ax.barh(c.label, c.r_vs_nifty_return_prev_6m,
        color=[FPI_C if v > 0 else DII_C for v in c.r_vs_nifty_return_prev_6m])
ax.axvline(0, color=INK, lw=0.8)
for _, r in c.iterrows():
    ax.text(r.r_vs_nifty_return_prev_6m + (0.02 if r.r_vs_nifty_return_prev_6m > 0 else -0.02),
            r.label, f"{r.r_vs_nifty_return_prev_6m:+.2f}",
            va="center", ha="left" if r.r_vs_nifty_return_prev_6m > 0 else "right", fontsize=9)
ax.set_xlim(-0.75, 0.75)
ax.set_xlabel("Correlation of flow intensity with previous 6-month Nifty return")
ax.set_title("Broad flows buy weakness; thematic flows chase strength", loc="left")
finish(fig, "06_flow_vs_past_returns.png",
       "Flow intensity = net flow / prior AUM. Gold vs Nifty only (no gold price series in this data). " + SRC)

# 7 — Rolling 20-session daily flows
fig, ax = plt.subplots(figsize=(11, 5.2))
# break the line across data gaps instead of interpolating over them
gap = roll.date.diff() > pd.Timedelta(days=10)
fpi_r = roll.fpi_nsdl_20d_cr.mask(gap)
dii_r = roll.dii_nse_20d_cr.mask(gap)
ax.plot(roll.date, fpi_r, color=FPI_C, lw=1.6,
        label="FPI equity, rolling 20 sessions (daily series)")
ax.plot(roll.date, dii_r, color=DII_C, lw=1.6,
        label="DII, rolling 20 sessions (daily series, provisional)")
ax.axhline(0, color=INK, lw=0.8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(cr))
ax.set_ylabel("₹ crore, trailing 20 sessions")
ax.set_title("The daily tug-of-war, smoothed over 20 sessions (2023 – Nov 2026)", loc="left")
ax.legend(frameon=False, fontsize=9)
finish(fig, "07_rolling20_daily.png",
       "Daily series only (DII from Jan 2023); strict 20-session window ends 5 Nov 2026; line breaks mark data gaps. Never spliced with monthly. " + SRC)

# ---------------- dashboard.html (plotly, CDN) ----------------
fig = make_subplots(rows=3, cols=2, vertical_spacing=0.09, horizontal_spacing=0.07,
                    subplot_titles=("Monthly FPI vs DII flows (₹ cr)",
                                    "Regime outcomes: median Nifty return %",
                                    "SIP gross vs equity net (₹ cr)",
                                    "SIP stoppage ratio % (Sep 2024+)",
                                    "Category rotation by year (₹ cr)",
                                    "Flow vs previous 6m return (r)"),
                    specs=[[{}, {}], [{}, {}], [{}, {}]])
fig.add_bar(x=reg.month, y=reg.fpi_nsdl_monthly_equity_cr, name="FPI (NSDL)",
            marker_color=FPI_C, row=1, col=1)
fig.add_bar(x=reg.month, y=reg.dii_monthly_total_cr, name="DII (NSE)",
            marker_color=DII_C, row=1, col=1)
fig.add_bar(x=[labels[r].replace("\n", " ") for r in order], y=s.median_return_pct,
            name="Median return %", marker_color=NIFTY_C, row=1, col=2,
            text=[f"n={int(s.loc[r].n)}" for r in order], textposition="outside")
fig.add_bar(x=sip.month, y=sip.equity_total_net_cr, name="Equity net",
            marker_color="#b9cbe4", row=2, col=1)
fig.add_scatter(x=sip.month, y=sip.sip_contribution_cr, name="SIP gross",
                line=dict(color=FPI_C, width=2), row=2, col=1)
fig.add_bar(x=acc.month, y=acc.sip_stoppage_ratio_pct, name="Stoppage %",
            marker_color=DII_C, row=2, col=2)
for col, c_ in zip(yearly.columns, colors):
    fig.add_bar(x=yearly.index.astype(str), y=yearly[col], name=col,
                marker_color=c_, row=3, col=1)
fig.add_bar(y=c.label, x=c.r_vs_nifty_return_prev_6m, orientation="h",
            name="r vs prev 6m", marker_color=NIFTY_C, row=3, col=2)
fig.update_layout(height=1250, barmode="group", template="plotly_white",
                  title_text="Who Moves Indian Markets? — dashboard (Jan 2020–Nov 2026)",
                  legend=dict(orientation="h", y=1.03))
rows = "".join(f"<tr><td>{r.finding}</td><td><b>{r.value}</b></td>"
               f"<td>{r.period}</td><td>{r.caveat}</td></tr>"
               for r in findings.itertuples())
html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Who Moves Indian Markets? — dashboard</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1150px;padding:0 1rem;color:{INK}}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}}td,th{{border:1px solid #d7dfe8;padding:.45rem .6rem;text-align:left}}
th{{background:#eef3f9}}.note{{color:{MUTED};font-size:.9rem}}</style></head><body>
<h1>Who Moves Indian Markets?</h1>
<p>Mutual fund flows, SIP behaviour &amp; FII/DII regimes, Jan 2020 – Nov 2026.
When foreign investors sell, does domestic SIP-driven money hold the market up —
and when does that support break?</p>
{fig.to_html(full_html=False, include_plotlyjs="cdn")}
<h2>Headline findings</h2>
<table><tr><th>Finding</th><th>Value</th><th>Period</th><th>Caveat</th></tr>{rows}</table>
<p class="note">Integrity: DII includes mutual funds (never added to MF flows);
SIP contribution is gross, not net equity inflow; NSE daily FII/DII figures are
provisional; monthly and daily series have different definitions and are never
spliced; correlation is not causation. {SRC}</p>
</body></html>"""
(OUT / "dashboard.html").write_text(html, encoding="utf-8")
print("wrote dashboard.html", len(html), "bytes;", len(findings), "findings rows")

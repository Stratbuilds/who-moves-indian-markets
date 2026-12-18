# Who Moves Indian Markets?

**Mutual Fund Flows, SIP Behaviour & FII/DII Regimes (Jan 2020 – Nov 2026)**

Descriptive research on public data — official AMFI monthly reports,
NSDL/NSE FII–DII flows and NSE Nifty 50 closes. **Not investment advice.**
One-page summary: [docs/write-up.md](docs/write-up.md) ·
Full findings: [docs/findings.md](docs/findings.md)

## Central question

When foreign investors (FII/FPI) sell Indian equities, does domestic
SIP-driven money hold the market up — and when does that support break?

## Headline findings

1. **The "domestic cushion" is the normal state of the market.** In
   37 of 71 months (52%, Jan 2021–Nov 2026) FIIs sold and domestic
   institutions bought, typically 1.48× the foreign selling in size —
   yet the median such month still fell 0.41%, and only 35% of cushion
   months rose. The cushion absorbs the *flow*; it does not guarantee
   the *price*. Worst case: Mar 2026, DII bought ₹126,462 cr against
   ₹117,775 cr of FPI selling and the Nifty still fell 11.31%.
2. **When both sides buy, the market usually rises** (25 months, median
   +2.17%, 80% up). Both sides selling happened once in 71 months.
3. **SIP money does not stop in the fall itself.** In all 6 months the
   Nifty fell more than 5%, equity fund net flow stayed positive and
   SIP contribution rose on average (+1.87%). The wobble comes the
   month *after* a big fall (−0.98% on average, rose in only 1 of 6).
4. **"₹32,000 cr SIP" is not "₹32,000 cr of buying."** SIP contribution
   is gross money in (₹8,532 cr in Jan 2020 → ₹31,965 cr in Nov 2026).
   Equity net flow was smaller than SIP gross in 45 of 83 months, and
   negative in 8 months (Jul 2020–Feb 2021 — a *rising* market).
5. **The money moved down the cap curve.** Small + mid cap took 40.6%
   of equity net flow in Jan–Nov 2026; large cap took 2.9%.
   Sectoral/thematic was the 2024 story (₹155,743 cr, 39.5% of equity
   net) and faded to ₹17,477 cr in the last 12 months. Gold ETFs took
   ₹70,123 cr in the last 12 months vs ₹31,955 cr in the prior 12.
6. **Broad equity flows do not chase past returns here** — flow
   intensity (net inflow ÷ prior-month AUM) is higher after weak
   6-month markets (small cap r = −0.52). The one clear
   return-chasing signature is sectoral/thematic (r = +0.46).
7. **Flows describe the month; they barely predict the next.**
   Same-month correlation of FPI flow with Nifty return is +0.62;
   next-month it is −0.18.

![Monthly FPI vs DII flows with Nifty](outputs/01_fpi_vs_dii_monthly.svg)

![SIP gross vs equity net flow](outputs/03_sip_vs_equity_net.svg)

## Questions this project answers

1. **SIP steadiness:** Do SIP inflows stay steady when markets fall, or do
   investors stop? (SIP contribution, stoppage ratio, new vs discontinued SIPs)
2. **FII/DII regimes:** In each of the four monthly regimes (FII buy/sell ×
   DII buy/sell), what did the Nifty 50 actually do?
3. **Category rotation:** Where does mutual-fund money rotate — large/mid/small
   cap, equity/debt/gold — and do flows chase past returns?

## Data (official sources first)

| Dataset | Source | Coverage |
|---|---|---|
| Mutual-fund category flows & AUM | AMFI monthly reports (official Excel files) | Jan 2020 – Nov 2026, monthly (83 reports, 5,111 category-month rows) |
| SIP contribution & accounts | AMFI SIP statistics (+ sourced secondary compilation for account history Sep 2024+) | Jan 2020 – Nov 2026, monthly |
| FII/FPI & DII cash-market flows | NSE (provisional, latest day) + official-series history via fii.markets (NSDL/NSE/SEBI) | Jan 2020 – Nov 2026, daily + monthly |
| Nifty 50 month-end closes | NSE archives `ind_close_all` files (official) | Dec 2019 – Nov 2026, monthly |

Headline magnitudes were cross-checked against official sources before
analysis — e.g. Nov 2026 FPI inflow of ₹156,489 cr matches NSDL exactly
(a record month). Full audit, URLs, limitations:
[docs/data-sources.md](docs/data-sources.md) ·
Cross-checks: [docs/cross-checks.md](docs/cross-checks.md) ·
Column definitions: [docs/data-dictionary.md](docs/data-dictionary.md) ·
Validation: [docs/validation-report.md](docs/validation-report.md)

## Integrity rules used throughout

- **DII includes mutual funds** — MF flows are never added to DII flows
  (that would double-count).
- **SIP contribution is gross** money paid in, not net equity inflow.
- **NSE FII/DII figures are provisional** in nature and labelled as such;
  daily and monthly flow series have different definitions and are
  never spliced together.
- **Correlation is not causation** — regime outcomes are descriptive.
- No fabricated or sample data; every dataset records source URL + access date.

## Charts

| Chart | What it shows |
|---|---|
| [01 FPI vs DII monthly](outputs/01_fpi_vs_dii_monthly.svg) | Foreign vs domestic flows with Nifty, Jan 2021–Nov 2026 |
| [02 Regime outcomes](outputs/02_regime_outcomes.svg) | Four monthly regimes vs Nifty returns |
| [03 SIP vs equity net](outputs/03_sip_vs_equity_net.svg) | SIP gross vs equity net; >5% fall months shaded |
| [04 SIP stoppage](outputs/04_sip_stoppage.svg) | Stoppage ratio Sep 2024–Nov 2026 |
| [05 Category rotation](outputs/05_category_rotation.svg) | Yearly net flows: large, mid+small, thematic, gold |
| [06 Flow vs past returns](outputs/06_flow_vs_past_returns.svg) | Do flows chase the previous 6 months? |
| [07 Rolling 20 sessions](outputs/07_rolling20_daily.svg) | Daily FPI/DII tug-of-war, 2023–Nov 2026 |
| [Dashboard](outputs/dashboard.html) | Interactive version + headline findings table |

## Repo structure

```
data/raw/         untouched downloads (AMFI, NSE, flow history) + manifests
                  (bulk AMFI/NSE files are gitignored; fetch scripts rebuild them)
data/processed/   cleaned monthly series built by src/ scripts
src/              fetch + cleaning + analysis + QA scripts (run in order below)
outputs/          charts (SVG; PNGs generated alongside) and dashboard
docs/             data sources, data dictionary, findings, write-up
```

## Reproduce

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/fetch_amfi_monthly.py     # AMFI monthly reports
.venv/bin/python src/fetch_amfi_sip.py         # AMFI SIP statistics page
.venv/bin/python src/fetch_fii_dii_daily.py    # FII/DII daily history + NSE snapshot
.venv/bin/python src/fetch_fii_dii_monthly.py  # FPI monthly (NSDL) + DII monthly by type (NSE)
.venv/bin/python src/fetch_nifty_monthly.py    # Nifty 50 month-end closes
.venv/bin/python src/clean_amfi.py             # tidy AMFI category panel + category mapping
.venv/bin/python src/clean_sip.py              # tidy SIP monthly series
.venv/bin/python src/clean_fii_dii.py          # FII/DII daily clean + monthly + rolling 20
.venv/bin/python src/validate_data.py          # validation report (docs/validation-report.md)
.venv/bin/python src/cross_checks.py           # official cross-checks (docs/cross-checks.md)
.venv/bin/python src/sip_backfill.py           # SIP account history Sep 2024+ (sourced per row)
.venv/bin/python src/analysis_regimes.py       # FII/DII four-regime analysis
.venv/bin/python src/analysis_sip_categories.py # SIP in falls + category rotation + findings table
.venv/bin/python src/make_charts.py            # 7 charts (outputs/*.svg/.png) + outputs/dashboard.html
.venv/bin/python src/qa_checks.py              # verify every quoted headline number vs data
```

Final QA (17 Dec 2026): the full pipeline was rerun from raw downloads
and reproduced every processed CSV and chart exactly; `src/qa_checks.py`
(193 checks) verifies every headline number quoted in this README, the
write-up and the findings against the processed data.

## Limitations

- Correlation is not causation: flows and returns are measured over the
  same month and influence each other. This is descriptive research,
  not a prediction model and not investment advice.
- SIP new/discontinued history before Sep 2024 could not be verified
  monthly, so stoppage analysis starts there (FY ratios give long context).
- Category flows are tested against Nifty 50 returns (no mid/small/gold
  price series in the data), so the return-chasing test is a broad-market
  proxy, not an own-benchmark test. Nifty 50 is a price index.
- Daily DII history starts Jan 2023, so daily regimes cover 2023–26
  while monthly regimes cover 2021–26.

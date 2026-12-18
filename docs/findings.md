# Findings — regimes, SIP, categories (analysis 15 Dec 2026; QA-verified 17 Dec 2026)

Generated from `src/analysis_regimes.py`, `src/cross_checks.py`,
`src/sip_backfill.py`, `src/analysis_sip_categories.py`. Headline numbers
consolidated in `data/processed/findings_table.csv` (value + period +
caveat per finding). Money in Rs crore. Caveats that apply to every
number below: correlation is not causation (flows and returns are measured
over the same month and influence each other); DII includes mutual funds,
so MF flows are never added to DII; NSE DII figures are provisional in
nature; Nifty 50 is a price index (dividends excluded); this is descriptive
research, not investment advice.

## Cross-check verdicts (docs/cross-checks.md)

- Nov 2026 magnitudes are real: FPI equity +₹156,489 cr matches NSDL
  exactly (record month, >2× the Nov 2020 record of ₹60,358 cr); DII
  selling ≈₹57–58k cr confirmed (press compilation −₹57,760 cr vs our
  by-type monthly −₹57,114 cr, 1.1% definition gap — monthly series kept,
  gap documented).
- AMFI Monthly Note Sep/Oct 2026 FII figures (−₹35,861 cr / −₹34,843 cr)
  match our monthly series to the crore.
- Daily-vs-monthly FPI gap = NSDL reporting-date lag: the 20 sessions
  30 Oct–27 Nov 2026 sum to ₹156,489.00 cr exactly; the 30 Nov trade
  (₹10,146 cr) was reported 1 Dec. Monthly regimes use monthly companions
  consistently; daily/rolling use the daily series; never spliced.

## SIP account-history decision

Official AMFI account details exist Apr–Nov 2026 only. Compiled
Sep 2024–Mar 2026 from secondary AMFI compilations (IIFL, INDmoney) with
per-row sources in `data/processed/sip_accounts_monthly.csv` (27 months
Sep 2024–Nov 2026). Validation: INDmoney Apr–Nov 2026 matches official
AMFI exactly for all 8 overlapping months. Apr 2025 flagged (legacy
defunct-SIP clean-up, stoppage 352.8% — exclude from behaviour averages).
Pre-Sep 2024 monthly history not compiled (unverifiable in reasonable
effort); FY stoppage ratios FY20–FY25 recorded instead
(`sip_stoppage_fy.csv`: 57.8% → 41.7% FY22 → 75.6% FY25). SIP analysis will
use contribution (Jan 2020–Nov 2026, gross) + stoppage Sep 2024 onward +
FY ratios for long context. No fabricated values; `sip_monthly.csv`
(official) unchanged.

## Monthly regimes, Jan 2021–Nov 2026 (71 months)

FPI monthly equity (NSDL) × DII monthly total (NSE by type) vs same-month
Nifty 50 return. Full table: `data/processed/regime_monthly.csv`,
summary: `regime_monthly_summary.csv`.

| Regime | Months | Share | Mean return | Median | Hit rate | Worst | Best |
|---|---:|---:|---:|---:|---:|---:|---:|
| Both buy | 25 | 35.2% | +2.48% | +2.17% | 80.0% | −3.48% | +8.73% |
| FPI sell, DII buy ("domestic cushion") | 37 | 52.1% | −0.91% | −0.41% | 35.1% | −11.31% | +7.46% |
| FPI buy, DII sell | 8 | 11.3% | +4.28% | +3.52% | 87.5% | −2.48% | +13.44% |
| Both sell | 1 | 1.4% | +6.50% | — | — | — | May 2021 only |

Reading (descriptive, not causal):

- The cushion regime is the norm, not the exception: in 37 of 71 months
  (52%) foreigners sold and domestic institutions bought. In those
  cushion months the median DII buying was 1.48× the FPI selling — domestic money
  more than replaced foreign money in size, yet the median month still
  fell 0.41% and only 35% of cushion months rose. Size of offset ≠ price
  support in the same month.
- Worst cushion month: Mar 2026 (FPI −₹117,775 cr, DII +₹126,462 cr,
  Nifty −11.31%) — the cushion absorbed the flow, not the fall.
- FPI-buy/DII-sell months had the strongest returns (mean +4.28%), but
  n=8 and Nov 2026 (+13.44%, record FPI inflow) is an outlier; excluding
  it the mean is +2.97%, median +3.50% (7 months).
- Both-sell happened once in 71 months (May 2021, Nifty +6.50%) — too
  rare to characterise; anyone claiming a "both sell = crash" rule from
  this sample is overfitting.
- Same-month correlations: FPI flow vs return r=+0.62, DII flow vs return
  r=−0.60, combined r=+0.27 (n=71). Next-month correlations are weak
  (FPI r=−0.18, DII r=+0.03, n=70): flows describe the month that
  happened far better than they predict the next one.
- 2026 context: Jan–Oct FPI −₹295,145 cr vs DII +₹572,862 cr; Nov flipped
  (FPI +₹156,489 cr, DII −₹57,114 cr). Jan–Nov FPI still −₹138,656 cr.

## Daily rolling-20 regimes, Feb 2023–Nov 2026 (482 classified sessions)

Classified by trailing 20-session FPI-NSDL and DII-NSE sums; outcome is
the forward 20-session Nifty return (aggregator close). Strict window:
sessions with any missing daily value in the window are excluded, so the
classified series ends 5 Nov 2026 and does not cover the late-Nov rally;
the last 20 classified sessions have no forward return yet, so outcome
statistics below cover 462 sessions (shares are of those 462).
Summary: `data/processed/regime_daily_summary.csv`.

| Regime (trailing 20d) | Sessions | Share | Mean fwd 20d | Median | Hit rate | Worst |
|---|---:|---:|---:|---:|---:|---:|
| Both buy | 186 | 40.3% | +0.36% | +0.19% | 51.6% | −9.15% |
| FPI sell, DII buy | 228 | 49.4% | +1.60% | +0.91% | 61.8% | −9.22% |
| FPI buy, DII sell | 48 | 10.4% | +3.56% | +2.94% | 87.5% | −3.00% |
| Both sell | 0 | 0% | — | — | — | never in window |

Overlapping windows mean sessions are not independent observations —
treat hit rates as descriptive, not as 462 separate trials.

## SIP behaviour in falls (Jan 2020–Nov 2026, 83 months)

SIP contribution is **gross** money paid in (₹8,532 cr Jan 2020 →
₹31,965 cr Nov 2026), not net equity inflow. Month-on-month changes carry
calendar noise (month length, holidays), so read buckets/medians, not any
single month. Tables: `sip_behaviour_monthly.csv`,
`sip_return_buckets.csv`, `sip_worst_months.csv`.

| Same-month Nifty return | Months | Mean SIP MoM change | Median | SIP rose in | Equity net positive in |
|---|---:|---:|---:|---:|---:|
| Fall >5% | 6 | +1.87% | +1.05% | 66.7% | 100% |
| Fall 0–5% | 29 | +0.91% | +0.53% | 48.3% | 93.1% |
| Rise 0–5% | 32 | +3.14% | +2.42% | 84.4% | 93.8% |
| Rise >5% | 16 | +0.19% | −0.44% | 43.8% | 75.0% |

Reading (descriptive, not causal):

- **SIP money does not stop in the fall itself.** In all 6 months the
  Nifty fell more than 5% (worst: Mar 2020 −23.25%, Mar 2026 −11.31%),
  open-ended equity net flow stayed positive and SIP contribution rose
  on average. SIPs are pre-committed debits; the fall month mostly
  reflects instructions set before it.
- **The wobble comes the month after.** After a >5% fall, SIP
  contribution fell on average −0.98% the next month and rose in only
  1 of 6 cases (small n — a reaction signal, not proof of mass
  stopping). Correlation of SIP MoM change with the *previous* month's
  return is r=+0.30 (n=82), vs same-month r=−0.09: SIP growth responds
  to last month's market, weakly and with a lag.
- **Equity net flow is a different animal from SIP gross.** Equity net
  was negative in only 8 of 83 months — Jul 2020–Feb 2021, a rising
  post-Covid market (profit-booking/lump-sum redemptions), not a crash.
  In 45 of 83 months equity net flow was smaller than SIP gross
  contribution, i.e. redemptions and non-SIP flows routinely offset a
  large part of SIP money. Anyone equating "₹32k cr SIP" with "₹32k cr
  buying" is overstating net demand.
- Equity net flow vs same-month return r=−0.29, vs previous-month
  r=−0.25 (n=83/82): net equity buying has been *stronger* in/after
  weak months — dip-buying and/or SIP steadiness against lump-sum
  profit-booking in rallies. Descriptive only.

### Stoppage ratio (Sep 2024–Nov 2026, 26 usable months)

Apr 2025 (352.8%, legacy clean-up) excluded. Median stoppage 80.1%;
mean 84.6% in down months (n=14) vs 88.2% in up months (n=12) — no
evidence stoppages spike in the fall month itself. Stoppage vs
previous-month return r=−0.42 (n=26): stoppages tend to be higher after
weak months, consistent with the lagged SIP wobble above. Stoppage
exceeded 100% (more SIPs discontinued than started) in 7 of 26 months:
Jan–Mar 2025, Mar–Apr 2026, Oct–Nov 2026. High churn coexists with
rising contribution because new SIPs are larger / existing amounts
step up — count churn ≠ money churn.

## Category rotation (AMFI open-ended, Jan 2020–Nov 2026)

"Flow intensity" = net inflow ÷ prior-month category AUM, so categories
of different sizes are comparable. Tables: `category_flows_monthly.csv`,
`category_period_summary.csv`, `flow_return_correlations.csv`.
Flexi Cap exists only from Jan 2021; Aug 2026 splits re-combined where
the old series was the exact sum (see category-mapping.md).

Yearly net flows, selected categories (₹ cr; 2026 = Jan–Nov):

| Year | Large | Mid | Small | Flexi | Sectoral/Thematic | Equity total | Gold ETF |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2020 | −2,356 | 538 | 1,386 | — | 8,296 | 9,102 | 6,631 |
| 2021 | 2,827 | 10,588 | 3,804 | 17,882 | 25,538 | 96,676 | 4,814 |
| 2022 | 13,673 | 20,550 | 19,795 | 21,997 | 20,864 | 161,044 | 459 |
| 2023 | −2,968 | 22,913 | 41,035 | 11,618 | 30,841 | 161,578 | 2,920 |
| 2024 | 19,415 | 34,303 | 34,223 | 40,961 | 155,743 | 394,260 | 11,226 |
| 2025 | 25,483 | 49,939 | 52,321 | 80,979 | 38,145 | 350,152 | 42,961 |
| 2026 (Jan–Nov) | 9,201 | 59,989 | 66,965 | 69,778 | 16,531 | 313,034 | 58,476 |

- **The centre of gravity moved down the cap curve.** Small+mid took
  40.6% of equity net flow in Jan–Nov 2026 (2023: 39.6%; 2021: 14.9%),
  while large-cap took 2.9%. Last 12 months: small ₹70,789 cr and mid
  ₹64,165 cr vs large ₹10,769 cr (prior 12m large was ₹25,927 cr).
  Flexi cap is the other big bucket (₹79,797 cr last 12m) — money
  prefers "manager decides" or smaller caps over explicit large-cap.
- **Sectoral/thematic was the 2024 story, then faded:** ₹155,743 cr in
  2024 (39.5% of equity net) → ₹17,477 cr in the last 12 months.
- **Gold became a real allocation:** Gold ETF net ₹70,123 cr in the
  last 12 months vs ₹31,955 cr prior 12m; Jan–Nov 2026 alone
  (₹58,476 cr) exceeds any full prior year in the sample by >4×.
- In down months, mean equity flow intensity was 0.95% of prior AUM vs
  0.67% in up months (n=34/48) — net equity buying intensity is
  higher when the market falls. Debt intensity flips sign (−0.80%
  down vs +0.91% up), driven by liquid/overnight treasury flows, not
  retail risk appetite — do not read debt totals as household sentiment.

### Do flows chase past returns?

Flow intensity vs lagged Nifty 50 returns (broad-market proxy for every
category; we hold no mid/small index series, so this is not an
own-benchmark test). Selected correlations, Jan 2020–Nov 2026:

| Series | Same month | Prev 1m | Prev 3m | Prev 6m |
|---|---:|---:|---:|---:|
| Equity total | −0.36 | −0.35 | −0.35 | −0.23 |
| Large cap | −0.40 | −0.43 | −0.48 | −0.29 |
| Mid cap | −0.39 | −0.36 | −0.42 | −0.36 |
| Small cap | −0.18 | −0.25 | −0.40 | −0.52 |
| Flexi cap | −0.21 | −0.05 | −0.24 | −0.16 |
| Sectoral/Thematic | −0.12 | +0.08 | +0.23 | +0.46 |
| Gold ETF | −0.04 | −0.01 | +0.02 | +0.04 |

- **Broad equity flows do not chase Nifty returns in this sample** —
  intensity is higher after weak 1–6 month returns (dip-buying /
  steady SIP against a smaller AUM base). Small-cap shows this most
  strongly at 6 months (r=−0.52).
- **Sectoral/thematic is the exception:** intensity rises after strong
  6-month markets (r=+0.46) — consistent with NFO/theme launches being
  timed into rallies (2024) and fading after. This is the one clear
  return-chasing signature, and it is a product-supply story as much
  as an investor-demand story.
- Gold ETF intensity is essentially uncorrelated with lagged Nifty
  returns — its 2025–26 surge is not explained by equity-market
  returns in this test (gold's own price path is not in our data;
  stated as a gap, not filled by assumption).

## Next

Charts + dashboard done 16 Dec (`src/make_charts.py`, 7 PNGs +
`outputs/dashboard.html`); one-page write-up and interview notes done
16 Dec (`docs/write-up.md`, `docs/interview-notes.md`). Final QA passed
17 Dec: full pipeline rerun from raw reproduced every processed CSV and
chart exactly, and `src/qa_checks.py` verifies every headline number
quoted in README/write-up/interview-notes/findings against the data.
Remaining: publish the public GitHub repo (by 20 Dec 2026).

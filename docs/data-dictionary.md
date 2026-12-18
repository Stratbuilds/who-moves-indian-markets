# Data dictionary (started 13 Dec 2026; processed files added 14–15 Dec 2026)

All money values are in **₹ crore** unless stated (₹1 crore = ₹10 million).
"Net" always means money in minus money out for the stated period.

## 1. AMFI monthly category flows — `data/raw/amfi/am<mon><yyyy>repo.xls`

One file per month, Jan 2020–Nov 2026. Worksheet 1 rows are scheme
categories (open-ended debt/equity/hybrid/passive, close-ended, interval,
fund-of-funds) with subtotals. Columns (exact headings vary slightly by
vintage; cleaning stage maps them to the names below):

| Field | Meaning |
|---|---|
| `month` | Calendar month the report covers (YYYY-MM) |
| `category` | Scheme category, e.g. Large Cap Fund, Mid Cap Fund, Small Cap Fund, Flexi Cap Fund, Liquid Fund, Gold ETF |
| `no_of_schemes` | Schemes in the category at month-end |
| `no_of_folios` | Investor accounts (folios, **not** people — one person holds many folios) |
| `funds_mobilised_cr` | Gross money collected in the month (SIP + lump sum together; AMFI does not split them here) |
| `redemptions_cr` | Gross money withdrawn in the month |
| `net_inflow_cr` | `funds_mobilised_cr − redemptions_cr`; negative = net outflow |
| `aum_cr` | Assets under management at month-end (moves with both flows and market returns — never read AUM change as flow) |

## 2. AMFI SIP statistics — `data/raw/amfi_sip_page.html`

| Field | Meaning |
|---|---|
| `sip_contribution_cr` | **Gross** amount collected through SIPs in the month. Not net, not equity-only. Available monthly from FY2016-17 on the AMFI page |
| `sip_accounts_outstanding_lakh` | Total live SIP accounts at month-end (lakh; 1 lakh = 100,000) |
| `sip_new_registered_lakh` | New SIPs registered in the month |
| `sip_discontinued_lakh` | SIPs discontinued **or tenure completed** in the month (both cases combined by AMFI) |
| `sip_accounts_contributing_lakh` | Accounts that actually paid an instalment in the month |
| `sip_aum_cr` | Assets held through SIPs at month-end |
| `sip_stoppage_ratio` (derived) | `sip_discontinued_lakh / sip_new_registered_lakh × 100`. Above 100 = more SIPs ended than started that month. It is **not** the share of investors quitting |

Note: the account-detail table on the AMFI page covers the current FY only;
earlier months must come from AMFI monthly PDFs / cross-checked secondary
compilations (see data-sources.md). April 2025 includes a legacy-SIP
clean-up — flag it, don't read it as normal behaviour.

## 3. Daily FII/DII flows — `data/raw/fii_dii_daily_fiimarkets.csv`

Daily, 2020-01-01–2026-11-30 as downloaded (1,717 rows). Secondary
aggregator (fii.markets) republishing official NSDL/NSE/SEBI series;
see data-sources.md for provenance and cross-checks.

| Column | Meaning | Coverage in downloaded file |
|---|---|---|
| `date` | Trading/reporting date | 1,717 rows |
| `fpi` | FPI net equity flow, NSDL custodian-based (final) | 1,671 non-null |
| `dii` | DII net cash-market flow, NSE category turnover | 949 non-null, **from 2023-01-31 only** |
| `mf` | Mutual funds' net equity trades on exchanges, SEBI | 1,714 non-null |
| `fpi_nse` | FPI net flow, NSE category turnover | 927 non-null, from 2023-01-31 |
| `dii_nsdl` | DII net flow, NSDL report | 124 non-null, from 2026-05-29 |
| `nifty`, `nifty_chg` | Nifty 50 close and daily % change (aggregator's copy — project uses official NSE closes instead) | 1,717 |
| `fpi_5d/10d/20d`, `dii_5d/10d/20d` | Aggregator's rolling sums (project recomputes its own) | varies |
| `combined` | Aggregator's FPI+DII (project recomputes; only where both exist) | 894 |
| `fii_prov`, `dii_prov` | NSE provisional (only from Dec 2026 in this source; empty in our window) | 0 |

**Critical:** DII includes mutual funds, insurers, banks, pension funds.
`mf` is a *subset* of `dii`. Never add them.

Monthly companions (same aggregator, pulled 14 Dec 2026 —
`src/fetch_fii_dii_monthly.py`, raw files + manifest in `data/raw/`):
FPI monthly net investment by asset class (NSDL) and DII monthly
net investment by type — bank/DFI/insurance/MF/NPS (NSE, from Jan 2021).
These give monthly regimes for 2021–2026 even though daily DII starts 2023.

## 4. NSE provisional snapshot — `data/raw/nse_fiidii_provisional_<date>.json`

Latest trading day only, from NSE's official endpoint. Fields: `category`
(FII/FPI or DII), `buyValue`, `sellValue`, `netValue` (₹ crore), `date`.
**Provisional** — final custodian figures can differ.

## 5. Nifty 50 month-end — `data/processed/nifty50_monthly.csv`

Built from official NSE `ind_close_all_<DDMMYYYY>.csv` daily files
(raw copies in `data/raw/nse_indices/`).

| Field | Meaning |
|---|---|
| `month` | YYYY-MM |
| `trading_date` | Last trading day of that month |
| `open/high/low/close` | Nifty 50 index values on that day (price index, dividends excluded) |
| `pe`, `pb`, `div_yield` | Index valuation ratios on that day |
| `monthly_return_pct` | `close / previous month close − 1`, in %. Dec 2019 included as base for Jan 2020 |
| `source_file` | Raw NSE file the row came from |

## 6. Processed files (cleaning part 1, 14 Dec 2026)

Built by `src/clean_amfi.py`, `src/clean_sip.py`, `src/clean_fii_dii.py`;
checked by `src/validate_data.py` → `docs/validation-report.md`.
Category renames/splits: `docs/category-mapping.md`.

### `data/processed/amfi_category_monthly.csv` (5,111 rows, Jan 2020–Nov 2026)

One row per month × scheme type × section × category, **including**
flagged subtotal/total rows and the FoF (Domestic) memo row — filter
`is_subtotal`/`is_total`/`is_memo` out before summing components.

| Field | Meaning |
|---|---|
| `month`, `scheme_type` (Open/Close/Interval/All/Memo), `section` (Debt/Equity/Hybrid/…, null on totals) | Panel keys |
| `category_raw` / `category` | AMFI name as published / normalised across vintages (pre-Aug-2026 combined categories keep a distinct label) |
| `is_subtotal`, `is_total`, `is_memo` | Row-type flags; memo = FoF Domestic, already included in underlying schemes |
| `no_of_schemes`, `folios` | Month-end counts (folios ≠ people) |
| `funds_mobilised_cr`, `redemptions_cr`, `net_inflow_cr` | Gross in, gross out, net (SIP + lump sum together) |
| `aum_cr`, `avg_aum_cr` | Month-end AUM, average AUM |
| `source_file` | Raw AMFI file the row came from |

### `data/processed/sip_monthly.csv` (83 rows, Jan 2020–Nov 2026)

`month`, `sip_contribution_cr` (**gross**, all scheme types — not net,
not equity-only), account fields in lakh
(`sip_accounts_outstanding_lakh`, `sip_new_registered_lakh`,
`sip_discontinued_lakh` incl. tenure completions,
`sip_accounts_contributing_lakh`), `sip_aum_cr`,
`sip_stoppage_ratio_pct` (derived). Account fields are present only
Apr–Nov 2026 (as published) and null before — never interpolated.

### `data/processed/fii_dii_daily_clean.csv` (1,717 rows, 2020-01-01–2026-11-30)

`date`, `fpi_nsdl_cr` (NSDL FPI net equity, final), `dii_nse_cr` (NSE
DII net, provisional nature, from 2023-01-31), `mf_sebi_cr` (SEBI MF net
equity trades — a **subset** of DII, never added to it), `fpi_nse_cr`
(NSE-reported FPI, provisional; different series from NSDL FPI),
`dii_nsdl_cr` (from 2026-05-29), plus `*_20d_cr` rolling 20-session
sums (null unless all 20 sessions present).

### `data/processed/fii_dii_monthly.csv` (83 rows, Jan 2020–Nov 2026)

Per series: `*_days` (non-null daily count), `*_coverage`
(complete/partial/missing vs `trading_days`), `*_daily_sum_cr` (sum of
available daily values; DII null unless coverage is complete — Jan 2023
partial). Monthly companions (preferred monthly figures):
`fpi_nsdl_monthly_equity_cr` / `_debt_cr` / `_total_cr` (NSDL monthly,
83 months) and `dii_monthly_bank/dfi/insurance/mf/nps/total_cr` (NSE
monthly by type, Jan 2021–Nov 2026; MF is part of the total). Daily sums
differ from monthly companion totals by definition/coverage — see
validation report; never splice the two.

## 7. Derived analysis outputs (built 15 Dec 2026)

| File | Contents |
|---|---|
| `regime_monthly.csv` / `regime_monthly_summary.csv` | 71 months Jan 2021–Nov 2026; regime by sign of FPI-NSDL monthly equity × DII-NSE monthly total; same/next-month Nifty return |
| `regime_daily_rolling.csv` / `regime_daily_summary.csv` | Trailing 20-session FPI/DII sums (482 classified sessions, strict window; 462 with a forward 20-session Nifty return) vs that forward return; overlapping windows, not independent trials |
| `sip_behaviour_monthly.csv` | SIP gross contribution + MoM change, Nifty return/drawdown, stoppage (Sep 2024+), equity/debt/hybrid/gold net flows, 83 months |
| `sip_return_buckets.csv` / `sip_worst_months.csv` | SIP/equity behaviour by same-month Nifty return bucket; 10 worst Nifty months with SIP response |
| `category_flows_monthly.csv` | Consistent open-ended category groups: net flow, AUM, flow intensity (net ÷ prior-month AUM × 100), lagged Nifty returns |
| `category_period_summary.csv` | Yearly net flows by category (2026 = Jan–Nov) + small+mid / large-cap shares of equity net |
| `flow_return_correlations.csv` | Flow-intensity correlations vs same-month and prev-1/3/6-month Nifty returns, with n per lag |
| `findings_table.csv` | Headline findings: value, period, caveat — the numbers the README/write-up may quote |
| `cross_check_results.csv` | 11 aggregator-vs-official checks with verdicts (docs/cross-checks.md) |
| `sip_accounts_monthly.csv` / `sip_stoppage_fy.csv` | New/discontinued SIPs Sep 2024–Nov 2026 (per-row source; Apr 2025 clean-up flagged) and FY stoppage ratios FY20–FY25 |

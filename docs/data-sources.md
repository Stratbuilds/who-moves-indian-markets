# Data-source audit — Day 1, 13 Dec 2026

Rule: official sources first. Where history is only available from a
secondary aggregator, this file says why, and how the numbers are
cross-checked against official publications. Every download records its
source URL and access date (manifests / raw-file headers).

---

## 1. AMFI monthly mutual-fund category flows & AUM ✅ official, downloaded

- **Source:** Association of Mutual Funds in India (AMFI), "AMFI Monthly"
  page: https://www.amfiindia.com/research-information/amfi-monthly
- **Files:** one Excel file per month on AMFI's portal, predictable URL:
  `https://portal.amfiindia.com/spages/am<mon><yyyy>repo.xls`
  (e.g. `amnov2026repo.xls`). PDF twin at the same path with `.pdf`.
- **Coverage obtained:** **83/83 months, Jan 2020 – Nov 2026, zero failures**
  (`src/fetch_amfi_monthly.py`, manifest `data/raw/amfi_manifest.csv` with
  URL, bytes, SHA-256, format, access date 2026-12-13).
- **Format:** worksheet 1 = category table (schemes, folios, funds mobilised,
  redemptions, net inflow/outflow, month-end AUM, average AUM; ₹ crore);
  worksheet 2 = new schemes launched. Mixed vintages: older files are
  xlsx content with an `.xls` name, newer files are legacy OLE `.xls` —
  parser must handle both (`openpyxl` + `xlrd`).
- **Verified:** Nov 2026 file equity subtotal net inflow ₹6,929.26 cr,
  industry net −₹4,178.72 cr, AUM ₹88,88,835 cr — matches AMFI's reported
  November 2026 figures exactly.
- **Limitations:**
  - SIP and lump-sum money are **not split** in these files.
  - Category names/layout changed over the years (e.g. "Ultra Short Duration"
    → "Ultra Short Term"; passive/ETF and SIF sections added). Cleaning stage
    needs an explicit category-mapping table; subtotal rows must not be
    summed with their components.
  - AMFI's main site intermittently drops connections (proxy/remote-close
    errors observed 13 Dec 2026); the portal file host was reliable.
    Fetch scripts retry.

## 2. AMFI SIP statistics ✅ official page downloaded; history gap noted

- **Source:** https://www.amfiindia.com/mutual-fund (SIP section),
  raw HTML saved unchanged to `data/raw/amfi_sip_page.html`
  (`src/fetch_amfi_sip.py`, accessed 2026-12-13).
- **What it gives:**
  - Month-wise **SIP contribution (₹ cr) by FY from FY2016-17** — full
    Jan 2020–Nov 2026 coverage in one table (13 rows × 12 cols).
  - **Account details** (outstanding / new registered / discontinued-or-tenure
    completed / contributing accounts, SIP AUM) — **current FY only**
    (Apr–Nov 2026, 12 rows × 7 cols) in the page HTML.
- **Gap & fallback:** new/discontinued SIP history before Apr 2026 is not in
  that table. Options, in order: (a) AMFI monthly report PDFs
  (`portal.amfiindia.com/spages/am<mon><yyyy>repo.pdf`) and AMFI Monthly
  Notes, which carry SIP account figures month by month; (b) secondary
  compilations of AMFI SIP data, cross-checked month-by-month against
  (a) for overlapping months and against the official contribution table.
  Decision in cleaning stage; whichever is used, provenance per month will
  be recorded. April 2025 legacy-SIP clean-up must be flagged.
- **Integrity:** SIP contribution is **gross**, across all scheme types —
  never present it as net equity inflow. Stoppage ratio = discontinued ÷
  new registered; it includes tenure completions.

## 3. FII/FPI & DII daily cash-market flows ⚠️ official latest day; history via aggregator

- **Official NSE:** report page https://www.nseindia.com/reports/fii-dii and
  JSON endpoint https://www.nseindia.com/api/fiidiiTradeReact publish
  **only the latest trading day's provisional** buy/sell/net (₹ cr) for
  FII/FPI and DII. No official free bulk archive of the daily provisional
  series exists; NSDL publishes final FPI flows but no matching daily DII
  series for most of the period. NSE terms also restrict redistribution of
  its raw data — another reason the repo ships fetch scripts + manifests
  rather than bulk raw NSE files.
- **Snapshot obtained:** 11 Dec 2026 provisional — FII/FPI net −₹444.45 cr,
  DII net +₹1,272.32 cr — saved raw to
  `data/raw/nse_fiidii_provisional_2026-12-13.json`. (Endpoint timed out on
  first attempt, succeeded on retry; script must keep retry logic.)
- **History source (secondary):** fii.markets free API,
  `https://fii.markets/api/v1/fii-dii/daily?from=2020-01-01&to=2026-11-30&format=csv`
  — republishes official series: FPI from NSDL custodian reports, DII from
  NSE category-wise turnover, mutual-fund exchange trades from SEBI.
  Downloaded raw to `data/raw/fii_dii_daily_fiimarkets.csv`
  (175,573 bytes, accessed 2026-12-13).
- **Coverage actually obtained:** 1,717 rows, 2020-01-01–2026-11-30.
  Non-null: `fpi` (NSDL) 1,671 · `mf` (SEBI) 1,714 · **`dii` only 949,
  starting 2023-01-31** · `fpi_nse` 927 from 2023-01-31 ·
  `dii_nsdl` 124 from 2026-05-29 · NSE provisional columns empty in-window.
- **Consequence for analysis design:**
  - Daily FII-vs-DII regimes: **Jan 2023 – Nov 2026** (both series present).
  - Monthly regimes back to 2021: use the aggregator's monthly companions —
    FPI monthly net investment (NSDL, from 1993) and **DII monthly net
    investment by type (NSE: bank/DFI/insurance/MF/NPS, Jan 2021–Nov 2026,
    71 rows)** — pulled raw 14 Dec 2026 (see access log below).
  - 2020 (Covid year): FPI daily + MF daily available; DII only via
    MF-as-subset framing, clearly labelled — never presented as full DII.
- **Cross-checks planned (cleaning stage):** (1) latest-day aggregator values
  vs official NSE provisional snapshot; (2) monthly FPI equity totals vs
  NSDL monthly FPI report; (3) monthly DII/MF totals vs AMFI Monthly Note
  FII/DII/MF equity-investment figures; (4) aggregator Nifty closes vs
  official NSE closes (§4) — project uses official closes regardless.
- **Integrity:** label NSE figures **provisional**; DII **includes** mutual
  funds (`mf` ⊂ `dii`) — never add them; NSDL FPI (final, custodian) and
  NSE FPI (provisional, exchange) are different series — never mix in one
  calculation without stating it.

## 4. Nifty 50 month-end history ✅ official NSE archives

- **Source:** NSE archives daily all-indices CSV, one file per trading day:
  `https://nsearchives.nseindia.com/content/indices/ind_close_all_<DDMMYYYY>.csv`
  (index name, date, OHLC, change, volume, turnover, P/E, P/B, div yield).
- **Method:** for each month Dec 2019–Nov 2026, walk back from month-end to
  the last trading day; save that day's raw file unchanged
  (`data/raw/nse_indices/`), extract the Nifty 50 row into
  `data/processed/nifty50_monthly.csv` with monthly % return
  (`src/fetch_nifty_monthly.py`). Dec 2019 included as the base for
  Jan 2020's return.
- **Spot-verified:** 31 Jan 2020 close 11,962.10; 30 Mar 2020 close 8,281.10;
  30 Nov 2026 close 26,150.55 — all read directly from the official files.
- **Limitations:** price index (dividends excluded — state it; total-return
  index would be a different series); NSE site can time out under repeated
  requests — script retries and caches raw files so re-runs are cheap.
  `niftyindices.com` historical backpage was tried and blocked
  (login redirect/proxy error, 13 Dec 2026) — not used. Stooq/Yahoo mirrors
  rejected: unofficial when the official archive works.

## Access log (13 Dec 2026)

| Dataset | Result |
|---|---|
| AMFI monthly Excel ×83 | ✅ all downloaded, manifest with SHA-256 |
| AMFI SIP page HTML | ✅ downloaded (1 retry after dropped connection) |
| FII/DII daily history CSV | ✅ 1,717 rows (DII from Jan 2023 — see gap above) |
| NSE provisional latest day | ✅ 11 Dec 2026 snapshot (after 1 timeout) |
| NSE index month-end files | ✅ 84/84 months Dec 2019–Nov 2026, raw files + `nifty50_monthly.csv` (Mar 2020 −23.2%, Nov 2026 +13.4% — sanity-checked). NSE archive intermittently times out; browser-like User-Agent + retries + raw-file caching fixed it |
| niftyindices.com backpage | ❌ blocked (login redirect) — official NSE archive used instead |

## Access log (14 Dec 2026, cleaning part 1)

Endpoints discovered from the aggregator's own API index
(https://fii.markets/api/v1, docs https://fii.markets/api; index saved raw
to `data/raw/fiimarkets_api_index.json`), pulled by
`src/fetch_fii_dii_monthly.py`, manifest
`data/raw/fii_dii_monthly_manifest.csv` (URL, access date, bytes, SHA-256):

| Dataset | Source URL | Result |
|---|---|---|
| FPI monthly net investment by asset class (NSDL) | `https://fii.markets/api/v1/fpi/monthly?from=2020-01&to=2026-11&format=csv&currency=inr` | ✅ 83 rows Jan 2020–Nov 2026, `data/raw/fpi_monthly_fiimarkets.csv` |
| DII monthly net investment by type (NSE: bank/DFI/insurance/MF/NPS/total) | `https://fii.markets/api/v1/dii/monthly?from=2021-01&to=2026-11&format=csv` | ✅ 71 rows Jan 2021–Nov 2026, `data/raw/dii_monthly_fiimarkets.csv` |

Validation finding (docs/validation-report.md): sums of the daily series
differ from these monthly companion totals by definition/coverage (daily
FPI misses 1–2 reporting days most months; daily DII is
banks+insurers+MF only, monthly DII total also includes DFI+NPS). Monthly
regimes will use the monthly companions consistently; daily/rolling
regimes use the daily series. The two are never spliced.

## Access log (15 Dec 2026, cleaning part 2)

- Official cross-checks (`src/cross_checks.py` → `docs/cross-checks.md`):
  AMFI Monthly Note Oct 2026 and NSDL Nov 2026 figures (press-reported)
  match the monthly companion series exactly; Nov 2026 magnitudes verified
  real. DII Nov 2026 press compilation (−₹57,760 cr) vs by-type monthly
  (−₹57,114 cr) = 1.1% definition gap, documented.
- SIP account backfill (`src/sip_backfill.py`): Sep 2024–Mar 2026 compiled
  from IIFL/INDmoney tables of AMFI data (per-row source URLs in
  `data/processed/sip_accounts_monthly.csv`), validated on Apr–Nov 2026
  overlap vs official AMFI page (exact, 8/8 months). Pre-Sep 2024 monthly
  history not compiled; FY stoppage ratios FY20–FY25 in
  `data/processed/sip_stoppage_fy.csv`. Apr 2025 clean-up flagged.

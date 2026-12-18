# Validation report — cleaning part 1

Generated 2026-12-17 by `src/validate_data.py` from the processed CSVs. Money in Rs crore unless stated. NSE FII/DII figures are provisional in nature; DII includes mutual funds (MF never added to DII); SIP contribution is gross, not net; correlation is not causation; no investment advice.

## AMFI category panel (`amfi_category_monthly.csv`)

- ✅ **83 contiguous months** — 5,111 rows, 2020-01..2026-11; 3,787 component rows, 909 subtotals, 332 totals, 83 memo (FoF Domestic), 99 normalised categories
- ✅ **Net = mobilised - redemptions** — max |difference| over 5,111 rows = 0.0041 cr (rounding only)
- ✅ **Subtotals = sum of components (never summed together)** — 593 section subtotals checked (the rest are section-aggregate rows with no listed components, e.g. interval schemes); max |net diff| 5.82e-11 cr, max |AUM diff| 9.31e-10 cr
- ✅ **Total A = open-ended subtotals; Grand Total = A+B+C** — all 83 months; max |diff| 5.82e-11 / 9.31e-10 cr

Equity subtotal vs sum of equity categories, sample months (incl. the Aug 2026 recategorisation):

| Month | Equity categories | Subtotal net | Sum of categories |
|---|---|---|---|
| 2020-01 | 10 | 7,877.40 | 7,877.40 |
| 2020-03 | 10 | 11,722.74 | 11,722.74 |
| 2021-12 | 11 | 25,082.54 | 25,082.54 |
| 2023-06 | 11 | 8,637.49 | 8,637.49 |
| 2026-07 | 11 | 24,697.39 | 24,697.39 |
| 2026-08 | 13 | 29,328.62 | 29,328.62 |
| 2026-11 | 13 | 6,929.26 | 6,929.26 |

- ✅ **Sample-month equity reconciliation** — subtotal equals component sum in every sample month
- ✅ **Nov 2026 vs AMFI reported figures** — equity net 6,929.26 cr (reported 6,929.26), industry net -4,178.72 cr (reported -4,178.72), AUM 8,888,835 cr (reported 88,88,835)
- ℹ️ **Nulls** — section is null on total/memo rows by design (419 rows); no_of_schemes/folios null on 1 row (Capital Protection Oriented Schemes, Jul 2026, published as '-'); all money columns complete.

## SIP monthly (`sip_monthly.csv`)

- ✅ **83 contiguous months, contribution complete** — Jan 2020 8,532 cr -> Nov 2026 31,965 cr (gross; Sep/Oct/Nov 2026 = 32,490/32,160/31,965 cr)
- ✅ **FY sums = AMFI stated FY totals** — FY2020-21 96,080; FY2021-22 124,566; FY2022-23 155,972; FY2023-24 199,219; FY2024-25 289,352; FY2025-26 349,589 cr, all exact
- ✅ **Account details only where published** — 8 months (2026-04..2026-11), null before; Nov 2026 new 49.62 lakh, discontinued/tenure-completed 50.87 lakh, stoppage ratio 102.5%, SIP AUM 1,947,452 cr. Pre-Apr-2026 new/discontinued history is still a gap (AMFI monthly PDFs / cross-checked secondary compilation -- next cleaning step).

## FII/DII daily + monthly (`fii_dii_daily_clean.csv`, `fii_dii_monthly.csv`)

- ✅ **Daily rows, no duplicate dates** — 1,717 rows 2020-01-01..2026-11-30; non-null FPI-NSDL 1,671, DII-NSE 949 (from 2023-01-31), MF-SEBI 1,714, FPI-NSE 927
- ✅ **Monthly sums recomputed from daily** — max |diff| 2.91e-11 cr; DII daily-aggregated monthly complete 2023-02..2026-11 (46 months), Jan 2023 flagged 'partial' (1/21 days) with null sum, missing before
- ✅ **Rolling 20-session fpi_nsdl_20d_cr vs aggregator** — identical where both present (942 rows, max |diff| 1.46e-11); ours is stricter -- null unless all 20 sessions present (942 non-null vs aggregator 1671, which sums over missing days)
- ✅ **Rolling 20-session dii_nse_20d_cr vs aggregator** — identical where both present (930 rows, max |diff| 1.46e-11); ours is stricter -- null unless all 20 sessions present (930 non-null vs aggregator 930, which sums over missing days)
- ✅ **Monthly companions present and internally consistent** — FPI monthly (NSDL equity) 83 months; DII monthly by type (NSE) 71 months Jan 2021-Nov 2026, components sum to total (max |diff| 1.46e-11 cr). Nov 2026: FPI equity 156,489 cr, DII total -57,114.34 cr (MF part -30,655.66 cr -- a subset, never added)
- ⚠️ **Daily sums ≠ monthly companion totals (definition/coverage gap, expected)** — FPI: sum of daily NSDL values minus NSDL monthly equity ranges -13,926 to 20,168 cr/month (median 15); daily FPI is missing 1-2 reporting days in 40 of 83 months. DII: sum of daily NSE DII minus NSE monthly DII total ranges -10,745 to 4,122 cr over 46 complete months (median -2,043); the daily file's DII is banks+insurers+MF only, while the monthly total also includes DFI and NPS. **Rule for analysis:** monthly regimes use the monthly companion series consistently (FPI monthly equity + DII monthly total, Jan 2021 on); daily/rolling regimes use the daily series (Jan 2023 on for DII). Never splice daily sums onto monthly totals.

## Coverage summary

| Dataset | Months | Coverage | Missing |
|---|---|---|---|
| AMFI category panel | 83 | 2020-01..2026-11 | none |
| SIP contribution (gross) | 83 | 2020-01..2026-11 | none |
| SIP account details | 8 | 2026-04..2026-11 | 2020-01..2026-03 (not on AMFI page; gap) |
| FPI monthly equity (NSDL) | 83 | 2020-01..2026-11 | none |
| DII monthly by type (NSE) | 71 | 2021-01..2026-11 | 2020 (series starts Jan 2021) |
| DII daily (NSE, provisional nature) | 46 complete months | 2023-02..2026-11 | Jan 2023 partial (1 day); before that none |
| Nifty 50 month-end (Day 1) | 84 | 2019-12..2026-11 | none |

## Result

All hard checks passed.

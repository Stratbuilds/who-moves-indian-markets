# Official cross-checks — cleaning part 2 (2026-12-15)

Aggregator history (fii.markets republishing NSDL/NSE/SEBI series) checked
against official figures from AMFI / NSDL / NSE as published or press-reported.
Money in Rs crore. NSE figures are provisional; DII includes mutual funds
(MF never added to DII); daily and monthly definitions are never spliced.

| Check | Ours | Reference | Diff | Verdict |
|---|---:|---:|---:|---|
| FPI equity Sep 2026 vs AMFI Monthly Note | -35,861.00 | -35,861.00 | 0.00 | exact match |
| FPI equity Oct 2026 vs AMFI Monthly Note | -34,843.00 | -34,843.00 | 0.00 | exact match |
| FPI equity Nov 2026 vs NSDL (press-reported) | 156,489.00 | 156,489.00 | 0.00 | exact match |
| FPI debt Nov 2026 vs NSDL (press-reported) | 8,447.00 | 8,447.00 | 0.00 | exact match |
| FPI debt Oct 2026 vs press-reported | 691.00 | 691.00 | 0.00 | exact match |
| Sum of daily FPI-NSDL, 20 sessions 30 Oct-27 Nov 2026, vs NSDL monthly Nov | 156,489.00 | 156,489.00 | 0.00 | exact match |
| Daily FPI-NSDL 30 Nov 2026 vs press '1 Dec buying' | 10,146.09 | 10,146.00 | 0.09 | match (rounding) |
| DII monthly-by-type total Nov 2026 vs press DII net selling | -57,114.34 | -57,760.00 | 645.66 | same magnitude, definition gap |
| MF (SEBI exchange) daily sum Nov 2026 vs press MF net selling | -22,219.66 | -22,220.00 | 0.34 | exact match |
| NSE provisional snapshot 11 Dec 2026 FII/FPI (official, stored raw) | -444.45 | — | — | official value stored |
| NSE provisional snapshot 11 Dec 2026 DII (official, stored raw) | 1,272.32 | — | — | official value stored |

## Verdicts

- **Nov 2026 magnitudes are real, not a data error.** FPI equity +₹156,489 cr matches NSDL exactly (record month); DII selling of roughly ₹57–58k cr is confirmed by press compilation (−₹57,760 cr) vs our by-type monthly total (−₹57,114 cr), a 1.1% definition gap.
- **Daily-vs-monthly FPI gap is a reporting-date lag**: daily NSDL values for the 20 sessions 30 Oct–27 Nov sum to the monthly total exactly; the 30 Nov trade was reported 1 Dec. Monthly regimes therefore use the monthly companion series consistently.
- **AMFI Monthly Note** Sep/Oct 2026 FII figures match our monthly series to the crore.
- **NSE provisional snapshot** (11 Dec 2026) is stored raw; the aggregator history ends 30 Nov 2026 so no same-day comparison exists — recorded rather than papered over.

## Sources (accessed 2026-12-15)

- amfi_note_oct2026: https://www.amfiindia.com/uploads/AMFI_Monthly_Note_October2026_cd03bc1103.pdf
- hindu_nov_fpi: https://www.thehindu.com/business/markets/fpis-invest-record-154-lakh-crore-in-indian-equities-in-november/article71757930.ece
- moneycontrol_nov_fpi: https://www.moneycontrol.com/news/business/148-foreign-funds-seek-india-entry-in-november-as-overseas-investment-flows-reverse-14103437.html
- et_nov_dii: https://economictimes.indiatimes.com/markets/stocks/news/fiis-return-to-indian-equities-diis-take-a-breather-what-should-retail-investors-make-of-the-shift/articleshow/136402542.cms
- finnovate_nsdl_nov: https://www.finnovate.in/learn/blog/fpi-flows-november-2026
- NSE provisional endpoint: https://www.nseindia.com/api/fiidiiTradeReact

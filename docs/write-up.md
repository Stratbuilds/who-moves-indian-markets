# Who Moves Indian Markets? — one-page write-up

**Mutual Fund Flows, SIP Behaviour & FII/DII Regimes, Jan 2020 – Nov 2026**
Descriptive research on public data. Not investment advice.

## The question

Every month the headlines say the same two things: "FIIs sold ₹X crore" and
"domestic investors bought ₹Y crore through SIPs." This project asks the
obvious follow-up with actual data: **when foreigners sell, does domestic
SIP-driven money hold the market up — and when does that support break?**

## What I did

- **83 months of AMFI data** (Jan 2020–Nov 2026): every official monthly
  category report, parsed into a tidy panel of 5,111 category-month rows,
  plus SIP contribution (₹8,532 cr in Jan 2020 → ₹31,965 cr in Nov 2026).
- **71 months of FPI vs DII flows** (Jan 2021–Nov 2026): FPI equity flows
  (NSDL series) against DII flows (NSE by-type series), each month sorted
  into one of four regimes — both buy, FPI sell/DII buy, FPI buy/DII sell,
  both sell — and matched to that month's Nifty 50 return (official NSE
  month-end closes).
- **Category rotation:** net flows by category (large/mid/small cap, flexi
  cap, sectoral/thematic, gold ETF…) measured as *flow intensity* — net
  inflow ÷ prior-month AUM — so big and small categories are comparable,
  then checked against the previous 1/3/6 months of Nifty returns to see
  whether flows chase past performance.
- **Cross-checks before analysis:** headline magnitudes were verified
  against official sources first — e.g. Nov 2026 FPI inflow of ₹156,489 cr
  matches NSDL exactly (a record month), and AMFI's Sep/Oct 2026 FII
  figures match to the crore. Details: [cross-checks.md](cross-checks.md).

## What I found

1. **The "domestic cushion" is the normal state of the market, not the
   exception.** In 37 of 71 months (52%) FIIs sold and domestic
   institutions bought. Domestic buying was typically 1.48× the foreign
   selling in size — yet the median such month still fell 0.41%, and only
   35% of cushion months rose. The cushion absorbs the *flow*; it does not
   guarantee the *price*. Worst case: Mar 2026, DII bought ₹126,462 cr
   against ₹117,775 cr of FPI selling and the Nifty still fell 11.31%.
2. **When both sides buy, the market usually rises** (25 months, median
   +2.17%, 80% up). The strongest months were FPI-buy/DII-sell (mean
   +4.28%), but there are only 8 of them and Nov 2026's record inflow
   skews the average (+2.97% without it). Both sides selling happened
   once in 71 months — too rare to build a rule on.
3. **SIP money does not stop in the fall itself.** In all 6 months the
   Nifty fell more than 5%, equity fund net flow stayed positive and SIP
   contribution rose on average (+1.87%). SIPs are pre-committed debits;
   the wobble comes the month *after* a big fall (−0.98% on average, rose
   in only 1 of 6 cases). Stoppage ratios tell the same lagged story
   (median 80.1% since Sep 2024; higher after weak months, r = −0.42).
4. **"₹32,000 cr SIP" is not "₹32,000 cr of buying."** SIP contribution is
   gross money in. Equity net flow was smaller than SIP gross in 45 of 83
   months, and was negative in 8 months (Jul 2020–Feb 2021 — a *rising*
   market, i.e. profit-booking, not a crash).
5. **The money moved down the cap curve.** Small + mid cap took 40.6% of
   equity net flow in Jan–Nov 2026; large cap took 2.9%. Sectoral/thematic
   was the 2024 story (₹155,743 cr, 39.5% of equity net) and faded to
   ₹17,477 cr in the last 12 months. Gold ETFs became a real allocation:
   ₹70,123 cr in the last 12 months vs ₹31,955 cr in the prior 12.
6. **Broad equity flows do not chase past returns here** — flow intensity
   is *higher* after weak 6-month markets (small cap r = −0.52), consistent
   with steady SIPs and dip-buying. The one clear return-chasing signature
   is sectoral/thematic (r = +0.46 vs previous 6-month returns) — theme
   launches timed into rallies, a product-supply story as much as an
   investor-demand story.
7. **Flows describe the month; they barely predict the next.** Same-month
   correlation of FPI flow with Nifty return is +0.62; next-month it is
   −0.18. Anyone using this month's flow headline as next month's forecast
   is over-reading it.

## Honest limitations

- Correlation is not causation: flows and returns are measured over the
  same month and influence each other.
- DII includes mutual funds, so MF flows are never added to DII flows
  (that would double-count). SIP contribution is gross, not net.
- NSE FII/DII figures are provisional in nature; daily and monthly series
  have different definitions and are never spliced together.
- SIP new/discontinued history before Sep 2024 could not be verified
  monthly, so stoppage analysis starts there (FY ratios give long context).
- Category flows are tested against Nifty 50 returns (no mid/small/gold
  price series in the data), so the return-chasing test is a broad-market
  proxy, not an own-benchmark test. Nifty 50 is a price index.

## Reproduce it

Every number above comes from scripts in `src/` reading processed data in
`data/processed/`; `README.md` lists the run order. Charts:
`outputs/01–07_*.png`, interactive version `outputs/dashboard.html`.
Full findings with tables: [findings.md](findings.md).

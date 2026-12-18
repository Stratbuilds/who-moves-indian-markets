"""Download daily FII/FPI and DII cash-market flows.

Why a secondary source for history: NSE's own FII/DII report page
(https://www.nseindia.com/reports/fii-dii) and its JSON endpoint
(https://www.nseindia.com/api/fiidiiTradeReact) publish only the LATEST
trading day's provisional figures; there is no official free bulk archive
of the daily provisional series. NSDL publishes final FPI flows but no
matching daily DII series for most of the period.

So history comes from fii.markets, a free aggregator that republishes
official NSDL (FPI), NSE (DII category turnover / provisional) and SEBI
(mutual fund) series as CSV. Cross-checks (see docs/data-sources.md):
  1. Latest day vs NSE's official provisional endpoint (saved raw here).
  2. Monthly FPI equity totals vs NSDL monthly FPI report.
  3. Monthly DII/MF totals vs AMFI Monthly Note FII/DII/MF figures.

Integrity: NSE figures are PROVISIONAL. DII includes mutual funds - never
add MF flows to DII flows (double-counting).

Usage: python src/fetch_fii_dii_daily.py [--start 2020-01-01] [--end 2026-11-30]
"""
import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36", "Accept": "text/csv,*/*"}
HISTORY_URL = "https://fii.markets/api/v1/fii-dii/daily"
NSE_LATEST_URL = "https://www.nseindia.com/api/fiidiiTradeReact"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2026-11-30")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Daily history (secondary aggregator of official series)
    r = requests.get(HISTORY_URL, headers=HEADERS, timeout=120,
                     params={"from": args.start, "to": args.end, "format": "csv"})
    r.raise_for_status()
    raw_path = RAW_DIR / "fii_dii_daily_fiimarkets.csv"
    raw_path.write_bytes(r.content)  # raw, unchanged

    df = pd.read_csv(raw_path, parse_dates=["date"])
    print(f"History file : {raw_path.relative_to(ROOT)} ({len(r.content)} bytes)")
    print(f"Source URL   : {r.url}")
    print(f"Accessed     : {date.today().isoformat()}")
    print(f"Rows         : {len(df)}")
    print(f"Date coverage: {df['date'].min().date()} to {df['date'].max().date()}")
    print("Non-null counts by column:")
    print(df.notna().sum().to_string())

    # 2) Official NSE provisional snapshot for the latest trading day
    try:
        rn = requests.get(NSE_LATEST_URL, headers=HEADERS, timeout=60)
        rn.raise_for_status()
        snap = rn.json()
        snap_path = RAW_DIR / f"nse_fiidii_provisional_{date.today().isoformat()}.json"
        snap_path.write_text(json.dumps(
            {"source_url": NSE_LATEST_URL,
             "accessed": date.today().isoformat(),
             "note": "NSE provisional cash-market figures, latest day only",
             "data": snap}, indent=2))
        print(f"\nNSE official provisional snapshot: {snap_path.relative_to(ROOT)}")
        for row in snap:
            print(f"  {row['date']}  {row['category']:<8} net Rs {row['netValue']} crore "
                  f"(buy {row['buyValue']}, sell {row['sellValue']})")
    except Exception as e:  # noqa: BLE001
        print(f"\nWARNING: NSE latest-day snapshot failed: {e}")


if __name__ == "__main__":
    main()

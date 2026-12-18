"""Download official NSE month-end Nifty 50 closing values.

Source: NSE archives daily all-indices file, one CSV per trading day:
https://nsearchives.nseindia.com/content/indices/ind_close_all_<DDMMYYYY>.csv

For each month we walk back from the last calendar day until a file exists
(that is the last trading day of the month). Raw daily files are saved
unchanged under data/raw/nse_indices/; the extracted Nifty 50 month-end
series (with monthly % return) goes to data/processed/nifty50_monthly.csv.

Dec 2019 is included so Jan 2020 has a previous close for its return.

Usage: python src/fetch_nifty_monthly.py [--start 2019-12] [--end 2026-11]
"""
import argparse
import calendar
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "nse_indices"
OUT = ROOT / "data" / "processed" / "nifty50_monthly.csv"
URL_TEMPLATE = "https://nsearchives.nseindia.com/content/indices/ind_close_all_{d}.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36", "Accept": "text/csv,*/*"}


def month_range(start: str, end: str):
    sy, sm = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    y, m = sy, sm
    while (y, m) <= (ey, em):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def fetch_month_end(year: int, month: int):
    last = date(year, month, calendar.monthrange(year, month)[1])
    for back in range(10):  # walk back over weekends/holidays
        d = last - timedelta(days=back)
        if d.weekday() >= 5:  # Sat/Sun: no trading, no file
            continue
        fname = f"ind_close_all_{d:%d%m%Y}.csv"
        dest = RAW_DIR / fname
        if dest.exists():
            content = dest.read_bytes()
        else:
            content = None
            for attempt in range(3):
                try:
                    r = requests.get(URL_TEMPLATE.format(d=f"{d:%d%m%Y}"),
                                     headers=HEADERS, timeout=20)
                    if r.status_code == 200:
                        content = r.content
                    break
                except requests.RequestException as e:
                    print(f"  retry {attempt + 1} for {fname}: {e}")
                    time.sleep(3)
            if content is None:
                continue
            dest.write_bytes(content)
            time.sleep(0.2)
        for line in content.decode("utf-8", "replace").splitlines():
            if line.startswith("Nifty 50,"):
                p = line.split(",")
                return {"month": f"{year}-{month:02d}", "trading_date": d.isoformat(),
                        "open": float(p[2]), "high": float(p[3]),
                        "low": float(p[4]), "close": float(p[5]),
                        "pe": float(p[10]), "pb": float(p[11]),
                        "div_yield": float(p[12]),
                        "source_file": f"data/raw/nse_indices/{fname}"}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2019-12")
    ap.add_argument("--end", default="2026-11")
    args = ap.parse_args()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)

    rows, missing = [], []
    for year, month in month_range(args.start, args.end):
        row = fetch_month_end(year, month)
        if row:
            rows.append(row)
            print(f"OK  {row['month']}  last trading day {row['trading_date']}  "
                  f"close {row['close']:,.2f}")
        else:
            missing.append(f"{year}-{month:02d}")
            print(f"MISSING {year}-{month:02d}")

    df = pd.DataFrame(rows)
    df["monthly_return_pct"] = df["close"].pct_change() * 100
    df.to_csv(OUT, index=False)
    print(f"\nMonths: {len(df)} ({df['month'].iloc[0]} to {df['month'].iloc[-1]}); "
          f"missing: {missing}")
    print(f"Written: {OUT.relative_to(ROOT)}  (accessed {date.today().isoformat()})")


if __name__ == "__main__":
    main()

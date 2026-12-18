"""Download AMFI monthly mutual-fund reports (official source).

Source: Association of Mutual Funds in India (AMFI), "AMFI Monthly" page
https://www.amfiindia.com/research-information/amfi-monthly
Each month links to an Excel file on portal.amfiindia.com, e.g.
https://portal.amfiindia.com/spages/amnov2026repo.xls

The files contain, by scheme category: number of schemes/folios, funds
mobilised, redemptions, net inflow/outflow and month-end AUM (Rs crore).
Note: they do NOT split SIP from lump-sum money (see docs/data-sources.md).

Raw files are saved unchanged under data/raw/amfi/. A manifest with URL,
byte size, SHA-256 and access date is written to data/raw/amfi_manifest.csv.

Usage: python src/fetch_amfi_monthly.py [--start 2020-01] [--end 2026-11]
"""
import argparse
import calendar
import csv
import hashlib
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "amfi"
MANIFEST = ROOT / "data" / "raw" / "amfi_manifest.csv"
URL_TEMPLATE = "https://portal.amfiindia.com/spages/am{mon}{year}repo.xls"
HEADERS = {"User-Agent": "Mozilla/5.0 (research project; contact via GitHub)"}


def month_range(start: str, end: str):
    sy, sm = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    y, m = sy, sm
    while (y, m) <= (ey, em):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def download(url: str, dest: Path, retries: int = 3) -> bytes:
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            if len(r.content) < 5000:
                raise ValueError(f"suspiciously small file: {len(r.content)} bytes")
            dest.write_bytes(r.content)
            return r.content
        except Exception as e:  # noqa: BLE001 - report and retry
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"failed after {retries} tries: {url} ({last_err})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2020-01")
    ap.add_argument("--end", default="2026-11")
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rows, failures = [], []
    for year, month in month_range(args.start, args.end):
        mon = calendar.month_abbr[month].lower()
        fname = f"am{mon}{year}repo.xls"
        url = URL_TEMPLATE.format(mon=mon, year=year)
        dest = RAW_DIR / fname
        try:
            content = dest.read_bytes() if dest.exists() else download(url, dest)
            rows.append({
                "month": f"{year}-{month:02d}",
                "file": f"data/raw/amfi/{fname}",
                "source_url": url,
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
                "accessed": date.today().isoformat(),
                # PK zip header = xlsx content despite .xls name; OLE = legacy xls
                "format": "xlsx" if content[:2] == b"PK" else "xls",
            })
            print(f"OK  {year}-{month:02d}  {len(content):>7} bytes  {rows[-1]['format']}")
        except Exception as e:  # noqa: BLE001
            failures.append((f"{year}-{month:02d}", str(e)))
            print(f"FAIL {year}-{month:02d}  {e}")
        time.sleep(0.2)  # be polite to the source server

    with MANIFEST.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"\nDownloaded/present: {len(rows)} months "
          f"({rows[0]['month']} to {rows[-1]['month']}); failures: {len(failures)}")
    for m, e in failures:
        print("  MISSING", m, e)
    print(f"Manifest: {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

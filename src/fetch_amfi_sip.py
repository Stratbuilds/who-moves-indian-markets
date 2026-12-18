"""Download AMFI's official SIP statistics page (raw HTML, unchanged).

Source: https://www.amfiindia.com/mutual-fund
The page carries, as HTML tables:
  1. Month-wise SIP contribution (Rs crore) by financial year, FY2016-17 on.
  2. Per-FY SIP account details: outstanding accounts, new SIPs registered,
     SIPs discontinued/tenure completed, contributing accounts,
     SIP contribution and SIP AUM (counts in lakh).

SIP contribution is GROSS money paid in through SIPs - it is not net
equity inflow and must not be compared directly with net category flows
without that caveat.

This script saves the raw page and inventories its tables. Tidying into a
monthly series happens in the cleaning stage.

Usage: python src/fetch_amfi_sip.py
"""
import io
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "amfi_sip_page.html"
URL = "https://www.amfiindia.com/mutual-fund"
HEADERS = {"User-Agent": "Mozilla/5.0 (research project; contact via GitHub)"}


def main():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    last_err = None
    for attempt in range(3):  # AMFI site intermittently drops connections
        try:
            r = requests.get(URL, headers=HEADERS, timeout=60)
            r.raise_for_status()
            break
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"attempt {attempt + 1} failed: {e}")
    else:
        raise RuntimeError(f"could not fetch {URL}: {last_err}")

    RAW.write_bytes(r.content)
    print(f"Saved raw page: {RAW.relative_to(ROOT)} ({len(r.content)} bytes)")
    print(f"Source: {URL}  accessed {date.today().isoformat()}")

    tables = pd.read_html(io.StringIO(r.text))
    print(f"\nHTML tables found: {len(tables)}")
    for i, t in enumerate(tables):
        cols = [str(c)[:40] for c in t.columns]
        print(f"  table {i}: {t.shape[0]} rows x {t.shape[1]} cols | {cols}")


if __name__ == "__main__":
    main()

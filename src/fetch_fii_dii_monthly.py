"""Download monthly FPI (NSDL) and DII-by-type (NSE) companions from fii.markets.

Endpoints discovered 2026-12-14 from the aggregator's own API index
(https://fii.markets/api/v1, docs https://fii.markets/api), which lists:
  /api/v1/fpi/monthly  "NSDL monthly FPI net investment since January 1993
                        by asset class ... currency=inr (default, Rs crore)"
  /api/v1/dii/monthly  "NSE cash market, monthly since January 2021: banks,
                        DFIs, insurance companies, mutual funds, NPS and
                        the DII total"
Common params: from/to (YYYY-MM), format=csv|json.

Why these exist in the project: daily DII (NSE category turnover) in the
daily file only starts 2023-01-31, so monthly FII-vs-DII regimes for
2021-2026 need the DII monthly-by-type series; and daily FPI (NSDL) has
~1-2 missing reporting days most months, so the NSDL monthly table is the
preferred monthly FPI figure. Secondary aggregator of official series --
see docs/data-sources.md. NSE figures are provisional in nature; DII
includes mutual funds (never add MF flows to DII flows).

Raw files are saved unchanged plus a manifest (URL, access date, bytes,
SHA-256) and the API index JSON for provenance.

Usage: python src/fetch_fii_dii_monthly.py
"""
import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
           "Accept": "text/csv,application/json,*/*"}
API_INDEX_URL = "https://fii.markets/api/v1"
JOBS = [
    # (url, params, raw filename)
    ("https://fii.markets/api/v1/fpi/monthly",
     {"from": "2020-01", "to": "2026-11", "format": "csv", "currency": "inr"},
     "fpi_monthly_fiimarkets.csv"),
    ("https://fii.markets/api/v1/dii/monthly",
     {"from": "2021-01", "to": "2026-11", "format": "csv"},
     "dii_monthly_fiimarkets.csv"),
]


def get(url, params=None):
    last_err = None
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, params=params, timeout=120)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            last_err = e
            print(f"attempt {attempt + 1} failed for {url}: {e}")
    raise RuntimeError(f"could not fetch {url}: {last_err}")


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    accessed = date.today().isoformat()
    manifest = []

    r = get(API_INDEX_URL)
    index_path = RAW_DIR / "fiimarkets_api_index.json"
    index_path.write_bytes(r.content)
    print(f"API index : {index_path.relative_to(ROOT)} ({len(r.content)} bytes)")

    for url, params, fname in JOBS:
        r = get(url, params)
        path = RAW_DIR / fname
        path.write_bytes(r.content)  # raw, unchanged
        df = pd.read_csv(path)
        manifest.append({
            "file": f"data/raw/{fname}", "source_url": r.url,
            "accessed": accessed, "bytes": len(r.content),
            "sha256": hashlib.sha256(r.content).hexdigest(),
            "rows": len(df), "columns": ";".join(df.columns),
        })
        print(f"\n{fname}: {len(r.content)} bytes, {len(df)} rows")
        print(f"  source URL: {r.url}  accessed {accessed}")
        print(f"  columns: {list(df.columns)}")
        print(df.head(3).to_string(index=False))
        print(df.tail(3).to_string(index=False))

    man_path = RAW_DIR / "fii_dii_monthly_manifest.csv"
    pd.DataFrame(manifest).to_csv(man_path, index=False)
    print(f"\nManifest: {man_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

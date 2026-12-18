"""SIP new/discontinued backfill decision + compilation (2026-12-15).

Official AMFI page gives account details for Apr-Nov 2026 only. Decision:
compile Sep 2024-Mar 2026 from secondary compilations of AMFI data
(IIFL tables Sep 2024-Nov 2025; INDmoney table Dec 2025-Mar 2026), each row
carrying its source, validated on the Apr-Nov 2026 overlap where INDmoney
matches official AMFI exactly for all 8 months, and IIFL's two tables agree
with each other. Pre-Sep 2024 monthly account history is NOT compiled
(scattered, unverifiable in reasonable effort); instead FY-level stoppage
ratios FY20-FY25 (AMFI, two secondary sources agreeing) are recorded.
Apr 2025 is flagged: legacy defunct-SIP clean-up (stoppage 352.8%).
No fabricated values; primary sip_monthly.csv is left unchanged.
Sources accessed 2026-12-15.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

IIFL_A = "https://www.indiainfoline.com/blog/contributing-sip-ratio-rebounds-even-as-stoppages-rise"
IIFL_B = "https://www.indiainfoline.com/blog/sip-share-in-incremental-folios-falls-as-investors-try-bottom-fishing"
INDMONEY = "https://www.indmoney.com/blog/mutual-funds/sip-stoppage-ratio-mutual-fund-investments"

# (month, new_lakh, discontinued_lakh) - IIFL tables, "Data Source: AMFI"
IIFL_ROWS = [
    ("2024-09", 66.39, 40.31), ("2024-10", 63.70, 38.80), ("2024-11", 49.47, 39.14),
    ("2024-12", 54.27, 44.91), ("2025-01", 56.19, 61.33), ("2025-02", 44.56, 54.70),
    ("2025-03", 40.19, 51.55), ("2025-04", 46.01, 162.32), ("2025-05", 59.15, 42.66),
    ("2025-06", 61.91, 48.16), ("2025-07", 68.69, 43.04), ("2025-08", 55.23, 41.15),
    ("2025-09", 57.73, 44.03), ("2025-10", 60.25, 45.10), ("2025-11", 57.14, 43.18),
]
# INDmoney table, "Source: AMFI SIP data" (Dec 2025-Mar 2026 backfill;
# Apr-Nov 2026 used only for overlap validation)
INDMONEY_ROWS = [
    ("2025-12", 60.46, 51.57), ("2026-01", 74.11, 55.46), ("2026-02", 65.72, 49.70),
    ("2026-03", 52.82, 53.38), ("2026-04", 50.71, 51.29), ("2026-05", 54.16, 51.70),
    ("2026-06", 55.51, 50.64), ("2026-07", 61.44, 50.30), ("2026-08", 66.40, 53.82),
    ("2026-09", 63.26, 49.68), ("2026-10", 50.68, 59.12), ("2026-11", 49.62, 50.87),
]
# FY stoppage ratios (%), AMFI via Equitymaster + Financial Express (agreeing)
FY_STOPPAGE = [("FY2020", 57.84), ("FY2021", 60.88), ("FY2022", 41.74),
               ("FY2023", 56.94), ("FY2024", 52.41), ("FY2025", 75.63)]


def main() -> None:
    official = pd.read_csv(ROOT / "data/processed/sip_monthly.csv").set_index("month")

    # Overlap validation: INDmoney Apr-Nov 2026 vs official AMFI page values.
    mismatches = []
    for month, new, disc in INDMONEY_ROWS:
        if month in official.index and pd.notna(official.loc[month, "sip_new_registered_lakh"]):
            if abs(new - official.loc[month, "sip_new_registered_lakh"]) > 0.005 or \
               abs(disc - official.loc[month, "sip_discontinued_lakh"]) > 0.005:
                mismatches.append(month)
    assert not mismatches, f"INDmoney/official mismatch: {mismatches}"
    print("Overlap validation: INDmoney Apr-Nov 2026 == official AMFI for all 8 months")

    rows = []
    for month, new, disc in IIFL_ROWS:
        rows.append({"month": month, "sip_new_registered_lakh": new,
                     "sip_discontinued_lakh": disc, "source": "secondary_iifl_amfi",
                     "source_url": IIFL_A if month <= "2025-09" else IIFL_B})
    for month, new, disc in INDMONEY_ROWS[:4]:  # Dec 2025-Mar 2026 only
        rows.append({"month": month, "sip_new_registered_lakh": new,
                     "sip_discontinued_lakh": disc, "source": "secondary_indmoney_amfi",
                     "source_url": INDMONEY})
    for month in official.index:
        r = official.loc[month]
        if pd.notna(r["sip_new_registered_lakh"]):
            rows.append({"month": month,
                         "sip_new_registered_lakh": r["sip_new_registered_lakh"],
                         "sip_discontinued_lakh": r["sip_discontinued_lakh"],
                         "source": "official_amfi_page",
                         "source_url": "https://www.amfiindia.com/mutual-fund"})
    out = pd.DataFrame(rows).sort_values("month").reset_index(drop=True)
    assert out.month.is_unique and len(out) == 27, out.month.tolist()
    out["sip_stoppage_ratio_pct"] = (100 * out.sip_discontinued_lakh
                                     / out.sip_new_registered_lakh).round(2)
    out["flag"] = ""
    out.loc[out.month == "2025-04", "flag"] = "legacy defunct-SIP clean-up; exclude from behaviour averages"
    out["accessed"] = "2026-12-15"
    out.to_csv(ROOT / "data/processed/sip_accounts_monthly.csv", index=False)

    fy = pd.DataFrame(FY_STOPPAGE, columns=["fy", "sip_stoppage_ratio_pct"])
    fy["source"] = "AMFI via Equitymaster + Financial Express (agreeing)"
    fy["accessed"] = "2026-12-15"
    fy.to_csv(ROOT / "data/processed/sip_stoppage_fy.csv", index=False)
    print(out.to_string(index=False))
    print("\nWrote sip_accounts_monthly.csv (27 months Sep 2024-Nov 2026) and sip_stoppage_fy.csv")


if __name__ == "__main__":
    main()

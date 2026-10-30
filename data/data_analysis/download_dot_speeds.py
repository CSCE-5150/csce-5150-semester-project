"""Download a sample of the NYC DOT Traffic Speeds dataset (i4gi-tjb9) for EDA.

Run from anywhere (needs: pip install pandas requests):
    python download_dot_speeds.py

Creates, next to this script:
    dot_speeds_sample.csv.gz  - raw readings for 4 sample weeks of 2025 (one per season)
    dot_segments.csv          - one row per road segment, with its geometry

Used by notebooks/nyc_dot_speeds_eda.ipynb.

The full dataset is tens of millions of rows (one reading per segment every 5 minutes
since 2017), so only one Monday-Sunday week per season is downloaded: about 250,000
rows per week. Each week covers every hour of every weekday, which is enough for the
peak/off-peak, weekday/weekend and seasonal comparisons.
"""
from __future__ import annotations

import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://data.cityofnewyork.us/resource/i4gi-tjb9.csv"
PAGE = 50_000
OUT_DIR = Path(__file__).resolve().parent

# One normal (non-holiday) Monday-Sunday week per season.
WEEKS = {
    "winter": ("2025-01-13", "2025-01-20"),
    "spring": ("2025-04-07", "2025-04-14"),
    "summer": ("2025-07-14", "2025-07-21"),
    "fall":   ("2025-10-13", "2025-10-20"),
}

READING_COLUMNS = "id,speed,travel_time,status,data_as_of,borough,link_name"
SEGMENT_COLUMNS = (
    "id,link_id,link_name,borough,owner,transcom_id,"
    "link_points,encoded_poly_line,encoded_poly_line_lvls,data_as_of"
)


def fetch(select: str, where: str, label: str) -> pd.DataFrame:
    """Page through the Socrata API until all rows matching `where` are read."""
    frames, offset = [], 0
    while True:
        params = {
            "$select": select,
            "$where": where,
            "$order": "data_as_of,id",
            "$limit": PAGE,
            "$offset": offset,
        }
        for attempt in range(5):
            try:
                r = requests.get(URL, params=params, timeout=300)
                if r.status_code == 400:   # bad query: retrying will not help
                    sys.exit(f"\nAPI rejected the {label} query: {r.text[:300]}")
                r.raise_for_status()
                break
            except requests.RequestException as exc:
                if attempt == 4:
                    sys.exit(f"\nDownload failed for {label}: {exc}")
                time.sleep(5 * (attempt + 1))
        page = pd.read_csv(io.StringIO(r.text), dtype=str)
        frames.append(page)
        offset += len(page)
        print(f"\r  {label}: {offset:,} rows", end="", flush=True)
        if len(page) < PAGE:
            break
    print()
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main() -> None:
    print("Downloading sample weeks of readings...")
    weeks = []
    for season, (start, end) in WEEKS.items():
        where = f"data_as_of >= '{start}T00:00:00' AND data_as_of < '{end}T00:00:00'"
        df = fetch(READING_COLUMNS, where, f"{season} ({start})")
        df["sample_week"] = season
        weeks.append(df)
        if df.empty:
            print(f"  WARNING: no rows for {season} week - the archive may have a gap there.")
    readings = pd.concat(weeks, ignore_index=True)
    out = OUT_DIR / "dot_speeds_sample.csv.gz"
    readings.to_csv(out, index=False, compression="gzip")
    print(f"Saved {len(readings):,} readings -> {out.name}")

    print("Downloading segment geometry (one day: 2025-10-15)...")
    seg = fetch(SEGMENT_COLUMNS,
                "data_as_of >= '2025-10-15T00:00:00' AND data_as_of < '2025-10-16T00:00:00'",
                "segments")
    seg = (seg.sort_values("data_as_of")
              .drop_duplicates("id", keep="last")
              .drop(columns="data_as_of"))
    out = OUT_DIR / "dot_segments.csv"
    seg.to_csv(out, index=False)
    print(f"Saved {len(seg):,} segments -> {out.name}")
    print("\nDone. Files created:")
    for name in ("dot_speeds_sample.csv.gz", "dot_segments.csv"):
        path = OUT_DIR / name
        if path.exists():
            print(f"  {name}  ({path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()

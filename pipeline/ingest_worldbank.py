"""Download remittance figures from the World Bank API and save them as parquet.

Indicators (personal remittances received):
    BX.TRF.PWKR.CD.DT   current US$
    BX.TRF.PWKR.DT.GD.ZS  % of GDP

Usage:
    python pipeline/ingest_worldbank.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MANIFEST = RAW / "manifest.json"

COUNTRIES = ["NGA", "GHA", "IND", "PAK", "KEN", "ZWE"]
INDICATORS = {
    "BX.TRF.PWKR.CD.DT": "remittances_usd",
    "BX.TRF.PWKR.DT.GD.ZS": "remittances_pct_gdp",
}
FIRST_YEAR = 2010
API = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
HEADERS = {"User-Agent": "japa-in-numbers data pipeline"}


def fetch(indicator: str) -> tuple[pd.DataFrame, str | None]:
    url = API.format(countries=";".join(COUNTRIES), indicator=indicator)
    params = {"format": "json", "date": f"{FIRST_YEAR}:{datetime.now().year}", "per_page": 1000}
    resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
        sys.exit(f"STOP: unexpected World Bank response for {indicator}: {str(payload)[:300]}")
    meta, rows = payload
    if meta.get("pages", 1) > 1:
        sys.exit(f"STOP: {indicator} has more than one page; raise per_page.")
    df = pd.DataFrame(
        {
            "country_code": r["countryiso3code"],
            "country": r["country"]["value"],
            "year": int(r["date"]),
            "indicator": indicator,
            "value": r["value"],
        }
        for r in rows
    )
    return df, meta.get("lastupdated")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    frames, updated = [], {}
    for indicator, name in INDICATORS.items():
        df, last_updated = fetch(indicator)
        df["measure"] = name
        frames.append(df)
        updated[indicator] = last_updated
        print(f"[worldbank] {indicator}: {len(df)} rows, {df['value'].notna().sum()} with values "
              f"(source updated {last_updated})")

    long = pd.concat(frames, ignore_index=True)
    long["downloaded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    out = PROCESSED / "wb_remittances.parquet"
    long.to_parquet(out, index=False)

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    manifest["worldbank"] = {
        "indicators": updated,
        "countries": COUNTRIES,
        "first_year": FIRST_YEAR,
        "rows": len(long),
        "downloaded_at": long["downloaded_at"].iloc[0],
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[worldbank] saved {len(long)} rows -> {out.name}")


if __name__ == "__main__":
    main()

"""Download the latest Home Office entry clearance visa datasets and save them as parquet.

The file link on gov.uk changes every quarter, so this script reads the data tables page,
finds the newest link by its title, and records which release it got in data/raw/manifest.json.

Usage:
    python pipeline/ingest_homeoffice.py            # find, download (if new), convert
    python pipeline/ingest_homeoffice.py --no-download   # convert the file already in data/raw
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MANIFEST = RAW / "manifest.json"

PAGE_URL = "https://www.gov.uk/government/statistical-data-sets/immigration-system-statistics-data-tables"
HEADERS = {"User-Agent": "japa-in-numbers data pipeline"}

# Link titles on the page, matched case-insensitively. The release period follows "year ending".
SOURCES = {
    "outcomes": r"^Entry clearance visa applications and outcomes detailed datasets, year ending (.+)$",
    "summary": r"^Entry clearance visas summary tables, year ending (.+)$",
    "occupation": r"^Sponsored work entry clearance visas by occupation and industry \(SOC 2020\), year ending (.+)$",
    "education": r"^Sponsored study entry clearance visas by course level, year ending (.+)$",
}

# Sheets in the detailed datasets file. The header sits on row 4 (three title rows above it).
SHEETS = {
    "Data_Vis_D01": "ho_visa_applications",
    "Data_Vis_D02": "ho_visa_outcomes",
}
HEADER_ROW = 3  # zero-based


def find_links() -> dict[str, dict[str, str]]:
    """Return {source: {url, title, period}} for each source found on the gov.uk page."""
    resp = requests.get(PAGE_URL, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    found: dict[str, dict[str, str]] = {}
    for a in soup.find_all("a", href=True):
        title = a.get_text(" ", strip=True)
        for key, pattern in SOURCES.items():
            m = re.match(pattern, title, re.I)
            if m and key not in found:
                found[key] = {"url": a["href"], "title": title, "period": m.group(1).strip()}
    missing = set(SOURCES) - set(found)
    if missing:
        sys.exit(f"STOP: could not find these links on {PAGE_URL}: {sorted(missing)}. "
                 "The page layout may have changed.")
    return found


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {}


def save_manifest(manifest: dict) -> None:
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_resumable(url: str, tmp: Path, attempts: int = 6) -> str | None:
    """Stream url into tmp, resuming from the bytes already saved if the connection drops."""
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        have = tmp.stat().st_size if tmp.exists() else 0
        headers = dict(HEADERS, **({"Range": f"bytes={have}-"} if have else {}))
        try:
            with requests.get(url, headers=headers, timeout=120, stream=True) as r:
                if r.status_code == 416:  # nothing left to fetch
                    return r.headers.get("Last-Modified")
                r.raise_for_status()
                mode = "ab" if have and r.status_code == 206 else "wb"
                with tmp.open(mode) as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                return r.headers.get("Last-Modified")
        except (requests.ConnectionError, requests.exceptions.ChunkedEncodingError,
                requests.Timeout) as e:
            last_error = e
            got = tmp.stat().st_size if tmp.exists() else 0
            print(f"  connection dropped at {got / 1e6:.1f} MB (attempt {attempt}/{attempts}), resuming ...")
            time.sleep(min(5 * attempt, 30))
    sys.exit(f"STOP: download failed after {attempts} attempts: {last_error}")


def download(key: str, link: dict[str, str], manifest: dict) -> Path:
    """Download a file unless the same URL is already on disk."""
    filename = link["url"].rsplit("/", 1)[-1]
    dest = RAW / filename
    entry = manifest.get(key, {})
    if dest.exists() and entry.get("url") == link["url"]:
        print(f"[{key}] already have {filename} ({entry.get('period')}), skipping download")
        return dest

    print(f"[{key}] downloading {filename} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_modified = fetch_resumable(link["url"], tmp)
    tmp.replace(dest)

    manifest[key] = {
        "title": link["title"],
        "period": link["period"],
        "url": link["url"],
        "file": filename,
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
        "last_modified": last_modified,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_manifest(manifest)
    print(f"[{key}] saved {dest.stat().st_size / 1e6:.1f} MB")
    return dest


def to_snake(name: str) -> str:
    return re.sub(r"[^0-9a-z]+", "_", name.strip().lower()).strip("_")


def convert_outcomes(path: Path, period: str) -> None:
    """Read the D01/D02 sheets and write one parquet file each, tagged with the release period."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for sheet, out_name in SHEETS.items():
        print(f"[outcomes] reading sheet {sheet} (this takes a minute) ...")
        df = pd.read_excel(path, sheet_name=sheet, header=HEADER_ROW)
        df.columns = [to_snake(str(c)) for c in df.columns]
        df = df.dropna(how="all")
        df["release_period"] = period
        df["source_file"] = path.name
        out = PROCESSED / f"{out_name}.parquet"
        df.to_parquet(out, index=False)
        print(f"[outcomes] {sheet}: {len(df):,} rows, columns {list(df.columns)} -> {out.name}")


# Summary-table sheets used for the cross-check, and the slice of the detailed data each one covers.
SUMMARY_SHEETS = {
    "Vis_03a": "Work",             # visa_type_group = Work
    "Vis_04": "Sponsored study",   # visa_type = Sponsored study
    "Vis_05": "Family",            # visa_type_group = Family
    "Vis_06": "Visitor",           # visa_type_group = Visitor
}


def convert_summary(path: Path, period: str) -> None:
    """Read the by-nationality summary tables into one tidy parquet file for the reconcile check."""
    frames = []
    for sheet, route in SUMMARY_SHEETS.items():
        raw = pd.read_excel(path, sheet_name=sheet, header=None, engine="odf")
        header = raw.index[raw.iloc[:, 0].astype(str).str.strip().eq("Rank")]
        if header.empty:
            sys.exit(f"STOP: no 'Rank' header row in summary sheet {sheet}; the layout may have changed.")
        df = raw.iloc[header[0] + 1:].copy()
        df.columns = [to_snake(str(c)) for c in raw.iloc[header[0]]]
        df = df.dropna(subset=["nationality"])
        df = df[pd.to_numeric(df["rank"], errors="coerce").notna()]  # drop footnote/total rows
        frames.append(pd.DataFrame({
            "summary_sheet": sheet,
            "route": route,
            "nationality": df["nationality"].astype(str).str.strip(),
            "applications": pd.to_numeric(df["applications"], errors="coerce"),
            "decisions": pd.to_numeric(df["decisions"], errors="coerce"),
            "granted": pd.to_numeric(df["applications_granted"], errors="coerce"),
            "refused": pd.to_numeric(df["applications_refused"], errors="coerce"),
        }))
    out_df = pd.concat(frames, ignore_index=True)
    out_df["release_period"] = period
    out = PROCESSED / "ho_summary_by_nationality.parquet"
    out_df.to_parquet(out, index=False)
    print(f"[summary] {len(out_df):,} rows from {list(SUMMARY_SHEETS)} -> {out.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-download", action="store_true", help="use the file already in data/raw")
    parser.add_argument("--only", choices=sorted(SOURCES), action="append",
                        help="download only these sources (default: all)")
    args = parser.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()

    if not args.no_download:
        links = find_links()
        for key in args.only or SOURCES:
            download(key, links[key], manifest)

    entry = manifest.get("outcomes")
    if not entry:
        sys.exit("STOP: no outcomes file recorded in data/raw/manifest.json. Run without --no-download.")
    convert_outcomes(RAW / entry["file"], entry["period"])

    summary = manifest.get("summary")
    if not summary:
        sys.exit("STOP: no summary file recorded in data/raw/manifest.json. Run without --no-download.")
    if summary["period"] != entry["period"]:
        sys.exit(f"STOP: summary ({summary['period']}) and detailed file ({entry['period']}) are different releases.")
    convert_summary(RAW / summary["file"], summary["period"])


if __name__ == "__main__":
    main()

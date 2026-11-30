"""Run the whole pipeline: gov.uk + World Bank -> parquet -> dbt models and checks -> dashboard CSVs and chart.

Usage (from the repository root, with the project environment):
    .venv/Scripts/python run_pipeline.py              # Windows
    .venv/bin/python run_pipeline.py                  # macOS / Linux
    .venv/Scripts/python run_pipeline.py --no-download   # rebuild from files already downloaded

Any failed check stops the run before the dashboard files and chart are written.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "pipeline"))

import ingest_homeoffice  # noqa: E402
import ingest_worldbank  # noqa: E402
import make_charts  # noqa: E402

DB = ROOT / "data" / "japa.duckdb"
EXPORT_DIR = ROOT / "dashboard" / "data"
# table -> full sort key, so each export is identical from run to run (clean diffs)
EXPORTS = {
    "mart_route_year": "display_order, year, route",
    "mart_route_year_ending_sep": "display_order, year_ending_sep, route",
    "mart_country_year": "display_order, year",
    "fct_visa_quarterly": "display_order, quarter_start, route, visa_type, applicant_type",
}


def run_dbt() -> None:
    # Run dbt as its own process, so it releases the DuckDB file before the export step opens it.
    bin_dir = Path(sys.executable).parent
    dbt = next((p for p in (bin_dir / "dbt.exe", bin_dir / "dbt") if p.exists()), None)
    if dbt is None:
        sys.exit("STOP: dbt is not installed in this Python. Run with the project environment (.venv); see README.")
    # cwd = root: paths in dbt/profiles.yml and dbt/models/sources.yml are relative to it
    result = subprocess.run([str(dbt), "build", "--project-dir", "dbt", "--profiles-dir", "dbt"], cwd=ROOT)
    if result.returncode != 0:
        sys.exit("STOP: dbt build failed (a model or a check did not pass). See the output above.")


def export_marts() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB), read_only=True) as con:
        con.execute("SET enable_progress_bar = false")
        for table, order in EXPORTS.items():
            out = EXPORT_DIR / f"{table}.csv"
            con.execute(f"COPY (SELECT * FROM main.{table} ORDER BY {order}) TO '{out.as_posix()}' (HEADER, DELIMITER ',')")
            rows = con.execute(f"SELECT COUNT(*) FROM main.{table}").fetchone()[0]
            print(f"[export] {table}: {rows:,} rows -> {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-download", action="store_true", help="use files already in data/raw")
    args = parser.parse_args()

    print("== 1/4 Home Office visa data")
    sys.argv = [sys.argv[0]] + (["--no-download"] if args.no_download else [])
    ingest_homeoffice.main()

    print("== 2/4 World Bank remittances")
    if args.no_download and (ROOT / "data" / "processed" / "wb_remittances.parquet").exists():
        print("[worldbank] --no-download: using existing parquet")
    else:
        ingest_worldbank.main()

    print("== 3/4 dbt models and checks")
    run_dbt()

    print("== 4/4 Dashboard data and README chart")
    export_marts()
    make_charts.main()
    print("Done. All checks passed.")


if __name__ == "__main__":
    main()

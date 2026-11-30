"""Draw the README headline chart from the dbt marts.

Usage:
    python pipeline/make_charts.py      (run_pipeline.py calls it after the checks pass)
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "japa.duckdb"
OUT_DIR = ROOT / "docs" / "images"

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SERIES = {"Study": "#2a78d6", "Work": "#eb6834"}  # categorical slots 1 and 2, validated
SOURCE = "Source: UK Home Office, Immigration System Statistics (OGL v3.0). Visas issued, main applicants and dependants."


def load(con: duckdb.DuckDBPyConnection):
    return con.execute("""
        SELECT route, year, issued, is_partial_year, period_label
        FROM main.mart_route_year
        WHERE nationality = 'Nigeria' AND route IN ('Study', 'Work')
        ORDER BY route, year
    """).df()


def headline_chart(df, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)

    partial_label = df.loc[df.is_partial_year, "period_label"].iloc[0] if df.is_partial_year.any() else None
    for route, color in SERIES.items():
        d = df[df.route == route]
        full, part = d[~d.is_partial_year], d[d.is_partial_year]
        ax.plot(full.year, full.issued, color=color, lw=2, marker="o", ms=5, label=f"{route} visas", zorder=3)
        # the latest year is partial: shown as an unconnected hollow marker, never joined to the full years
        if not part.empty:
            ax.plot(part.year, part.issued, ls="none", marker="o", ms=7, mfc=SURFACE, mec=color, mew=2, zorder=3)
        peak = full.loc[full.issued.idxmax()]
        # peak label: above the study peak; left of the work peak (the study line crosses to its right)
        above = route == "Study"
        ax.annotate(f"{int(peak.issued):,}\n{route.lower()}, {int(peak.year)}", (peak.year, peak.issued),
                    xytext=(0, 12) if above else (-12, 2), textcoords="offset points",
                    ha="center" if above else "right", va="bottom" if above else "center",
                    fontsize=9.5, color=TEXT, fontweight="bold")
        last = full.iloc[-1]
        ax.annotate(f"{int(last.issued):,}", (last.year, last.issued),
                    xytext=(0, 10) if above else (0, -16), textcoords="offset points",
                    ha="center", fontsize=9, color=TEXT_2)

    if partial_label:
        yr = int(df.loc[df.is_partial_year, "year"].iloc[0])
        top = df.loc[df.is_partial_year, "issued"].max()
        ax.annotate(f"{partial_label}\n(hollow markers)", (yr, top), xytext=(0, 18), textcoords="offset points",
                    ha="center", fontsize=8.5, color=MUTED)

    ax.set_title("UK visas issued to Nigerian nationals, study and work, 2015-2026",
                 loc="left", fontsize=13.5, color=TEXT, fontweight="bold", pad=14)
    ax.set_ylim(0, df.issued.max() * 1.22)
    ax.set_xticks(sorted(df.year.unique()))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f}k" if v else "0")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.tick_params(colors=MUTED, labelsize=9, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    leg = ax.legend(frameon=False, loc="upper left", fontsize=9.5)
    for t in leg.get_texts():
        t.set_color(TEXT_2)
    fig.text(0.01, 0.01, SOURCE, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out, facecolor=SURFACE)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB), read_only=True) as con:
        df = load(con)
    out = OUT_DIR / "nigeria_study_work_visas.png"
    headline_chart(df, out)
    print(f"[charts] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""
Exoplanet analyzer using NASA Exoplanet Archive (public data).

Fetches confirmed exoplanet data via the TAP service, then runs a set of
analyses: basic statistics, discovery-method breakdown, habitable-zone
filtering, and Earth-similarity ranking. Results are saved as CSV and PNG.
"""

from __future__ import annotations

import argparse
import sys
from io import StringIO
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TAP_ENDPOINT = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"

# Columns pulled from the Planetary Systems (ps) table.
# See: https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html
COLUMNS = [
    "pl_name",        # planet name
    "hostname",       # host star
    "discoverymethod",
    "disc_year",
    "pl_orbper",      # orbital period (days)
    "pl_rade",        # radius (Earth radii)
    "pl_bmasse",      # mass (Earth masses)
    "pl_eqt",         # equilibrium temperature (K)
    "pl_orbsmax",     # semi-major axis (AU)
    "st_teff",        # stellar effective temperature (K)
    "st_rad",         # stellar radius (solar radii)
    "st_lum",         # log10(stellar luminosity / solar)
    "sy_dist",        # distance (pc)
]


def fetch_exoplanets(limit: int | None = None) -> pd.DataFrame:
    """Query NASA Exoplanet Archive TAP for default-parameter rows."""
    top = f"TOP {limit} " if limit else ""
    adql = (
        f"SELECT {top}{', '.join(COLUMNS)} "
        "FROM ps WHERE default_flag = 1"
    )
    url = f"{TAP_ENDPOINT}?query={quote(adql)}&format=csv"
    print(f"Fetching from NASA Exoplanet Archive...")
    with urlopen(url, timeout=120) as resp:
        text = resp.read().decode("utf-8")
    df = pd.read_csv(StringIO(text))
    print(f"Retrieved {len(df)} planets.")
    return df


def summarize(df: pd.DataFrame) -> None:
    print("\n=== Basic statistics ===")
    print(f"Total planets:   {len(df)}")
    print(f"Unique host stars: {df['hostname'].nunique()}")
    print(f"Discovery years: {int(df['disc_year'].min())} – {int(df['disc_year'].max())}")

    print("\nRadius (Earth radii):")
    print(df["pl_rade"].describe().round(2).to_string())
    print("\nOrbital period (days):")
    print(df["pl_orbper"].describe().round(2).to_string())

    print("\nTop discovery methods:")
    print(df["discoverymethod"].value_counts().head(8).to_string())


def habitable_zone_candidates(df: pd.DataFrame) -> pd.DataFrame:
    """Rough habitable-zone filter using equilibrium temperature and radius.

    - 180 K <= T_eq <= 310 K  (liquid-water-plausible range)
    - 0.5 R_earth <= R <= 1.8 R_earth (rocky-planet range)
    """
    mask = (
        df["pl_eqt"].between(180, 310)
        & df["pl_rade"].between(0.5, 1.8)
    )
    hz = df.loc[mask].copy()
    hz = hz.sort_values("pl_eqt").reset_index(drop=True)
    return hz


def earth_similarity_index(df: pd.DataFrame) -> pd.DataFrame:
    """Compute a simplified Earth Similarity Index (ESI).

    ESI combines radius and equilibrium temperature against Earth's values
    (1.0 R_earth, 255 K). Values close to 1.0 indicate Earth-like conditions.
    Reference: Schulze-Makuch et al. 2011 (simplified, 2-parameter form).
    """
    r_ref, t_ref = 1.0, 255.0
    w_r, w_t = 0.57, 5.58

    r = df["pl_rade"]
    t = df["pl_eqt"]

    esi_r = (1 - ((r - r_ref) / (r + r_ref)).abs()) ** (w_r / 2)
    esi_t = (1 - ((t - t_ref) / (t + t_ref)).abs()) ** (w_t / 2)
    esi = (esi_r * esi_t) ** 0.5

    out = df.assign(esi=esi).dropna(subset=["esi"])
    return out.sort_values("esi", ascending=False).reset_index(drop=True)


def plot_overview(df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))

    ax = axes[0, 0]
    df["disc_year"].dropna().astype(int).value_counts().sort_index().plot(
        kind="bar", ax=ax, color="#4C72B0", width=0.9
    )
    ax.set_title("Discoveries per year")
    ax.set_xlabel("Year")
    ax.set_ylabel("Count")
    ax.tick_params(axis="x", labelsize=7, rotation=90)

    ax = axes[0, 1]
    counts = df["discoverymethod"].value_counts().head(6)
    ax.pie(counts, labels=counts.index, autopct="%1.1f%%", startangle=90)
    ax.set_title("Discovery method (top 6)")

    ax = axes[1, 0]
    sub = df.dropna(subset=["pl_orbper", "pl_rade"])
    ax.scatter(sub["pl_orbper"], sub["pl_rade"], s=6, alpha=0.4, c="#55A868")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Orbital period (days)")
    ax.set_ylabel("Radius (Earth radii)")
    ax.set_title("Period vs radius")
    ax.axhline(1.0, color="red", linestyle="--", linewidth=0.8, label="Earth")
    ax.legend()

    ax = axes[1, 1]
    sub = df.dropna(subset=["pl_eqt", "pl_rade"])
    ax.scatter(sub["pl_eqt"], sub["pl_rade"], s=6, alpha=0.4, c="#C44E52")
    ax.axvspan(180, 310, color="green", alpha=0.1, label="HZ temp band")
    ax.axhspan(0.5, 1.8, color="blue", alpha=0.08, label="Rocky radius band")
    ax.set_xlabel("Equilibrium temperature (K)")
    ax.set_ylabel("Radius (Earth radii)")
    ax.set_yscale("log")
    ax.set_title("Temperature vs radius")
    ax.legend(fontsize=8)

    fig.suptitle("NASA Exoplanet Archive — overview", fontsize=14)
    fig.tight_layout()
    fig.savefig(out_path, dpi=130)
    print(f"Saved plot: {out_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None,
                        help="Limit rows fetched (default: all)")
    parser.add_argument("--outdir", type=Path, default=Path("output"),
                        help="Directory for CSVs and plots")
    parser.add_argument("--cache", type=Path, default=Path("exoplanets.csv"),
                        help="Local cache of the fetched dataset")
    parser.add_argument("--refresh", action="store_true",
                        help="Force re-download even if cache exists")
    args = parser.parse_args()

    args.outdir.mkdir(parents=True, exist_ok=True)

    if args.cache.exists() and not args.refresh:
        print(f"Loading cached data from {args.cache}")
        df = pd.read_csv(args.cache)
    else:
        df = fetch_exoplanets(limit=args.limit)
        df.to_csv(args.cache, index=False)
        print(f"Cached to {args.cache}")

    summarize(df)

    hz = habitable_zone_candidates(df)
    print(f"\n=== Habitable-zone candidates: {len(hz)} ===")
    cols = ["pl_name", "hostname", "pl_rade", "pl_eqt", "pl_orbper", "sy_dist"]
    print(hz[cols].head(15).to_string(index=False))
    hz.to_csv(args.outdir / "habitable_zone.csv", index=False)

    esi = earth_similarity_index(df)
    print("\n=== Top 15 by Earth Similarity Index ===")
    print(esi[["pl_name", "hostname", "pl_rade", "pl_eqt", "esi"]].head(15).to_string(index=False))
    esi.to_csv(args.outdir / "esi_ranking.csv", index=False)

    plot_overview(df, args.outdir / "overview.png")

    print("\nDone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

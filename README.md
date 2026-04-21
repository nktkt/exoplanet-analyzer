# Exoplanet Analyzer

A lightweight Python tool that pulls confirmed exoplanet data from the
[NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) and runs a
set of analyses: basic statistics, habitable-zone filtering, Earth Similarity
Index (ESI) ranking, and overview plots.

No API key is required — the tool queries the public TAP service.

## Features

- **Data fetch** — Queries the `ps` (Planetary Systems) table via the TAP API
  and caches the result locally as CSV.
- **Summary statistics** — Counts, discovery years, radius/period distributions,
  and a breakdown of discovery methods.
- **Habitable-zone candidates** — Filters planets with equilibrium temperature
  between 180 K and 310 K and radius between 0.5 and 1.8 Earth radii.
- **Earth Similarity Index** — Computes a simplified two-parameter ESI
  (radius + equilibrium temperature) following Schulze-Makuch et al. (2011).
- **Visualization** — Saves a 4-panel overview plot:
  discoveries per year, discovery-method pie chart, period vs. radius, and
  temperature vs. radius with habitable-zone bands highlighted.

## Requirements

- Python 3.9+
- `pandas`, `numpy`, `matplotlib`

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# First run: fetches the catalog and caches it to exoplanets.csv
python planet_analyzer.py

# Force re-download of the latest catalog
python planet_analyzer.py --refresh

# Limit rows (useful for quick tests)
python planet_analyzer.py --limit 500

# Custom output directory
python planet_analyzer.py --outdir results
```

### Outputs

| Path | Description |
| --- | --- |
| `exoplanets.csv` | Cached raw dataset from NASA Exoplanet Archive |
| `output/habitable_zone.csv` | Planets passing the habitable-zone filter |
| `output/esi_ranking.csv` | All planets ranked by Earth Similarity Index |
| `output/overview.png` | 4-panel overview figure |

## Example Results

At the time of writing, the catalog returns ~6,160 confirmed planets
(1992–2026). Highlights:

- **Transit** is the dominant discovery method (~73%).
- **Habitable-zone candidates** include Kepler-62f, LHS 1140 b, TOI-715 b,
  and Kepler-1649 c.
- **Top ESI score** (~0.94) goes to Kepler-1649 c.

## Data Source

Planet data is retrieved from the NASA Exoplanet Archive, operated by
Caltech/IPAC under contract with NASA. See the
[column documentation](https://exoplanetarchive.ipac.caltech.edu/docs/API_PS_columns.html)
for field definitions.

## License

MIT

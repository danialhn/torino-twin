# Torino Twin

An independent transport engineering prototype for Corso Orbassano, Turin. It combines a SUMO model of three local screenlines with a public traffic observatory built on the 5T feed.

**Dashboard:** https://danialhn.github.io/torino-twin/

## What is included

- `network/`: OpenStreetMap derived SUMO network (gzip encoded in four base64 parts), detector definitions and local routes.
- `src/calibrate.py`: iterative count calibration using a supplied profile.
- `src/sumo_runner.py`: seeded SUMO demand generation and detector aggregation.
- `src/monitor.py`: public 5T feed ingestion with timestamp and quality checks.
- `dashboard/`: responsive traffic view; missing readings remain missing.
- `.github/workflows/dashboard.yml`: scheduled publication to GitHub Pages.
- `examples/synthetic_counts.csv`: fictional counts for a reproducible demonstration.

## Run locally

Use Python 3.11 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python src/calibrate.py
python src/monitor.py
python -m http.server 8000 --directory dashboard
```

Open http://localhost:8000. SUMO must be available as `sumo` on PATH; set `SUMO_EXE` to its executable if necessary. The calibration output is written to `runs/calibration/fit.json`. To use your own authorized counts, pass `--profile path/to/counts.csv` with columns `bin,40095,40097,40098` and 12 rows of counts per five minutes. Keep private inputs outside the repository.

## Method and limitations

The three screenlines are modeled independently with short local paths. Lane coverage and sensor matching are provisional. The model does not establish a validated connected corridor or support signal control decisions. The included example is synthetic; it does not reproduce the private historical study. The dashboard shows source observations, not live SUMO predictions.

The workflow requests a snapshot every five minutes. GitHub may delay scheduled jobs; the page displays the source window and flags stale data. Enable GitHub Pages with **GitHub Actions** as the source, then run the workflow manually to initialize it. Availability depends on the upstream feed and GitHub Actions.

## Data and attribution

Traffic observations: [5T public feed](https://opendata.5t.torino.it/get_fdt), owned by Città di Torino. [5T dataset description](https://www.5t.torino.it/wp-content/uploads/2018/03/scheda_fdt.pdf) describes the measurements as indicative. No privately supplied workbook is included.

Road network: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the [ODbL](https://opendatacommons.org/licenses/odbl/). The network is an adaptation for SUMO and is distributed under ODbL 1.0. SUMO is developed by Eclipse.

This is an independent project. References to organizations identify data sources and do not imply endorsement.

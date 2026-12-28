# Demand-Aware Maintenance Scheduling for Urban EV Charging Networks

This repository contains the manuscript, implementation, UrbanEV input data,
generated schedules, seed-level results, and publication figures for the paper.

## Reproduce the experiments

Create a Python environment, install the dependencies, and run:

```bash
python -m pip install -r requirements.txt
python run_maintenance_experiments.py \
  --seeds 12 --sensitivity-seeds 4 --pattern-seeds 10 \
  --jobs-per-week 10 --job-pattern clustered
```

Detailed outputs and experimental conventions are documented in `EXPERIMENTS.md`.

## Compile the manuscript

```bash
pdflatex network_aware_ev_maintenance.tex
bibtex network_aware_ev_maintenance
pdflatex network_aware_ev_maintenance.tex
pdflatex network_aware_ev_maintenance.tex
```

## Data provenance

The experiments use `volume.csv`, `s_price.csv`, `distance.csv`, and `inf.csv`
from the UrbanEV dataset. UrbanEV was released under CC0 1.0; its license is
included in `data/UrbanEV/LICENSE`. See `data/UrbanEV/README.md` for the source
publication and upstream repository.


# Reproducing the maintenance experiments

Run from `SOICT_EV_maintenance` after installing the dependencies in
`requirements.txt`:

```bash
python run_maintenance_experiments.py \
  --seeds 12 --sensitivity-seeds 4 --pattern-seeds 10 \
  --jobs-per-week 10 --job-pattern clustered
```

The study uses the 275 UrbanEV zones. Pre-February observations fit an
hour-of-week demand predictor; the 672 hours of February form the test horizon.
Demand, price, distance, and station-location inputs are observed. Maintenance
jobs, health predictions, capacity withdrawals, crew limits, and cost coefficients
are semi-synthetic because UrbanEV does not contain maintenance logs or failure
records. Their values and random seeds are saved in `results/config.json`.

Principal outputs are:

- `results/central_raw.csv` and `central_summary.csv`: five policies on 12 paired instances;
- `results/pattern_raw.csv` and `pattern_summary.csv`: clustered-versus-diffuse boundary test;
- `results/sensitivity_raw.csv` and `sensitivity_summary.csv`: crew and health-signal sensitivity;
- `figures/`: publication-ready PDF and PNG figures; and
- `results/seed0_schedules.json`: an auditable example schedule for every policy.

All policy comparisons use common random numbers within a seed. The intervals in
the paper are normal 95% intervals for paired seed-level cost differences; they
describe simulation uncertainty and should not be interpreted as population-level
causal confidence intervals.

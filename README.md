# EV charger maintenance: internal drafts, code and data

## Read first
In `EV_maintenance_Campaign/draft_tex/` (`.tex` and `.pdf`):

| File | Content | Compile with |
|---|---|---|
| `draft_internal_math_en` | Mathematical version, linked to the SOICT paper | pdfLaTeX, twice |

The SOICT paper is in `Original/network_aware_ev_maintenance.tex` (pdfLaTeX; class files in `Original/soict-template/`).

## Layout
Keep the two folders side by side: the campaign code imports the data loader from `Original/`.

- `Original/`: SOICT paper, its code and results, and the UrbanEV input data (`data/UrbanEV/`, CC0, licence included).
- `EV_maintenance_Campaign/*.py`: only the code behind the results in the drafts (see the next section).
- `tables_v2/`, `tables_saa/`: cost tables for the average week, the 19 past weeks and the 4 February weeks.
- `tables_sens/`: cost tables for the other behaviour and load settings. The largest folder; needed only for `sensitivity.py`,
  `sens_pconst.py`, `analyze_bias_variance.py` and `analyze_saturation.py`.
- `results_saa/`: raw results (`*_raw.csv`) and summaries (`*_summary.md`).

## Which script does what
To understand the method, read `oracle_v2.py`, `tables_saa.py`, `solve.py` and `spread.py`.

| Result in the drafts | Run | Summarise |
|---|---|---|
| Cost tables | `tables_v2`, `scenarios`, `tables_saa`, `tables_feb` | |
| February study (PAIR and SEP by number of jobs and crews) | `run_saa` | `analyze_saa` |
| Number of training weeks | `robust_saa` | `analyze_robust` |
| 17 test weeks | `rolling`, `spread` | `analyze_rolling`, `analyze_spread` |
| Behaviour and load settings | `sensitivity`, `sens_pconst` | `analyze_sensitivity`, `analyze_sens_pconst` |
| Slopes (one-half rule) | | `analyze_bias_variance` |
| Switching rule | | `analyze_saturation` |
| Crews and campaign length | `tactical_saa`, `tactical_pconst` | `analyze_saa`, `analyze_tactical_pconst` |
| Sign of interactions | `check_interaction_sign` | |

Shared modules, not run directly: `common`, `oracle_v2` (equilibrium), `evaluate_v2` (cost of a schedule), `solve` (MILP), `offline`
(HiGHS fallback), `instances` (job lists), `run_v2`, `tactical_v2`, `pconst_common`, `pconst_report`.

## Run
    python -m pip install -r requirements.txt
    cd EV_maintenance_Campaign
    python check_interaction_sign.py      # about 15 s, no solver needed
    python analyze_spread.py              # rebuilds a summary from saved results
    python spread.py                      # finds all runs saved, so solves nothing

Experiments skip runs already in `results_saa/`. To rerun one, move its `_raw.csv` file away first. Order from scratch:

1. `tables_v2.py`, `scenarios.py`, `tables_saa.py`, `tables_feb.py`: build tables (about 5-6 minutes per week of data on 10 processes)
2. `run_saa.py`, then `robust_saa.py`: February study and learning curve
3. `rolling.py`, then `spread.py`: 17 test weeks
4. `sensitivity.py all`, `sens_pconst.py` (again with `PCONST_PLUS=1`): behaviour and load settings
5. `tactical_saa.py`, `tactical_pconst.py`: crews and campaign length
6. the matching `analyze_*.py` scripts

The saved results used Gurobi, which needs a licence. `--offline` switches to HiGHS through SciPy, but it recomputes the
Gurobi rows and overwrites them, so work on a copy.

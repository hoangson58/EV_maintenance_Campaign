"""Compare own-model and full SAA scoring on matched tactical schedules."""
import argparse

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

import run_saa as saa
from pconst_report import matched, report
from tactical_pconst import POLICIES, grid

BASE = ("SEP_SAA", "PAIR_SAA")
PLANNERS = (*BASE, *POLICIES)
PRICES = (0, 100, 250, 500, 1000, 2000)


def decisions(raw):
    raw = raw.copy()
    for policy, field in zip(BASE, ("sep_saa_pred", "saa_pred")):
        mask = raw.policy.eq(policy)
        raw.loc[mask, "own_pred"] = raw.loc[mask, field]
    fields = ["own_pred", "saa_pred", "delay", "crew_weeks", "cost_out"]
    if not np.isfinite(raw[fields]).all().all():
        raise ValueError("Missing or invalid tactical costs")
    rows = []
    for (delta, seed), group in raw.groupby(["delta", "seed"]):
        g = group.sort_values(["B", "W", "policy"]).reset_index(drop=True)
        if g.zones.nunique() != 1 or not g.crew_weeks.eq(g.B*g.W).all():
            raise ValueError(f"Inconsistent tactical inputs for {(delta, seed)}")
        for price in PRICES:
            fixed = g.delay + price*g.crew_weeks
            realized = g.cost_out + fixed
            best = realized.idxmin()
            oracle = g.loc[best]
            for scoring, field in (("own", "own_pred"), ("full", "saa_pred")):
                predicted = g[field] + fixed
                for planner in PLANNERS:
                    choice = predicted[g.policy.eq(planner)].idxmin()
                    r = g.loc[choice]
                    rows.append(dict(scoring=scoring, solver=r.solver, seed=seed, delta=delta,
                        c_crew=price, alternatives=len(g)//len(PLANNERS), planner=planner,
                        B=r.B, W=r.W, own_pred=r.own_pred, saa_pred=r.saa_pred,
                        disruption_pred=r[field], disruption_out=r.cost_out, delay=r.delay,
                        crew_weeks=r.crew_weeks, crew=price*r.crew_weeks,
                        total_pred=predicted[choice], total_out=realized[choice],
                        oracle_B=oracle.B, oracle_W=oracle.W, oracle_policy=oracle.policy,
                        oracle_total=realized[best], regret_out=realized[choice]-realized[best]))
    return pd.DataFrame(rows)


def summarize(df, pooled):
    keys = ["scoring", "delta"] + ([] if pooled else ["c_crew"])
    records = []
    for key, g in df.groupby(keys, sort=False):
        panel = g.pivot(index=["seed", "c_crew"], columns="planner", values="total_out")
        regrets = g.groupby("planner").regret_out.mean()
        sep = panel.SEP_SAA
        for planner in PLANNERS:
            diff = sep - panel[planner]
            paired = diff.groupby(level="seed").sum()
            nz = paired[paired != 0]
            p = np.nan
            if len(paired) >= 2 and planner != "SEP_SAA":
                p = wilcoxon(nz, alternative="two-sided").pvalue if len(nz) else 1.
            records.append(dict(zip(keys, key), planner=planner, mean_regret=regrets[planner],
                mean_total=panel[planner].mean(),
                saving_pct=100*diff.sum()/sep.sum() if sep.sum() else np.nan,
                wins=int((paired > 0).sum()), seeds=len(paired), p_two_sided=p))
    return pd.DataFrame(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    quick = parser.parse_args().quick
    folder = saa.OUT / "test" if quick else saa.OUT
    raw, coverage = matched(saa.OUT / "tactical_raw.csv", folder / "tactical_pconst_raw.csv",
                            BASE, POLICIES, saa.KEY, list(grid(quick)))
    df = decisions(raw)
    saa.write(df, folder / "tactical_pconst_decisions.csv")
    notes = [coverage,
             "Each planner chooses from its own schedules. Own scoring uses its disruption model. "
             "Full scoring uses the complete pairwise SAA prediction. Ties favor smaller B then W. "
             "The oracle minimizes realized total across all matched schedules.",
             "Savings use pooled realized totals relative to SEP_SAA under the same scoring rule. "
             "Wins and two-sided Wilcoxon tests use paired seeds, summing the six prices per seed "
             "for pooled comparisons. Means average seed and price observations. "
             "NA denotes a self-comparison or fewer than two seeds."]
    tables = []
    if len(df):
        for pooled in (True, False):
            summary = summarize(df, pooled)
            for scoring, g in summary.groupby("scoring", sort=False):
                label = "pooled over prices" if pooled else "by crew price"
                tables.append((f"{scoring.title()} scoring {label}", g.drop(columns="scoring")))
    report(folder / "tactical_pconst_summary.md", "Tactical crew and horizon choices", notes, tables)


if __name__ == "__main__":
    main()

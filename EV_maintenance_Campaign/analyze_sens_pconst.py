"""Compare MNL policies on common setting, instance and week keys."""
import argparse

import numpy as np
import pandas as pd

import sensitivity as sens
from analyze_sensitivity import compare, saving
from pconst_common import CONSTANT
from pconst_report import matched, report

BASE = ("SEP", "PAIR", "HALF")
POLICIES = (*BASE[1:], *CONSTANT)


def summarize(raw):
    records = []
    for setting, group in raw.groupby("setting", sort=False):
        panel = group.pivot(index=sens.INSTANCE + ["w"], columns="policy", values="oracle")
        sizes = panel.groupby(level=sens.INSTANCE).SEP.transform("size")
        complete = panel[sizes == len(sens.WEEKS)]
        for policy in POLICIES:
            _, p, _ = compare(complete, policy)
            pct = saving(panel, policy)
            wins = int(((panel.SEP - panel[policy]).groupby(level="w").sum() > 0).sum())
            row = dict(setting=setting, policy=policy, matched=len(panel),
                       paired_instances=len(complete)//len(sens.WEEKS),
                       saving_pct=pct, p_two_sided=p, weeks_won=wins,
                       weeks=panel.index.get_level_values("w").nunique())
            for pattern in ("clustered", "dispersed"):
                sub = panel[panel.index.get_level_values("pattern") == pattern]
                row[pattern+"_pct"] = saving(sub, policy)
            records.append(row)
    result = pd.DataFrame(records)
    if len(result):
        result["min_saving_pct"] = result.groupby("policy").saving_pct.transform("min")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    test = parser.parse_args().test
    folder = sens.OUT / "test" if test else sens.OUT
    base = folder / "sensitivity_raw.csv"
    if test and (folder / "sens_pconst_test_base.csv").exists():
        base = folder / "sens_pconst_test_base.csv"
    names = sens.TEST_SETTINGS if test else sens.SETTINGS
    tasks = [task for setting in names for task in sens.grid(setting, test)]
    raw, coverage = matched(base, folder / "sens_pconst_raw.csv", BASE, CONSTANT,
                            sens.KEY, tasks)
    for name, g in raw.groupby("setting"):
        params = sens.SETTINGS[name]
        if not (g[list(params)].eq(pd.Series(params)).all().all()
                and g.n_train.eq(len(sens.HIST)+g.w-1).all()
                and g.test_week.eq("feb_w"+g.w.astype(str)).all()
                and np.isfinite(g.oracle).all()):
            raise ValueError(f"Inconsistent sensitivity data for {name}")
    summary = summarize(raw)
    sens.write(summary, folder / "sens_pconst_summary.csv")
    notes = [coverage, f"Baseline file is `{base.name}`. Matching requires no SEP slots.",
             "Savings use pooled oracle costs relative to SEP. A week wins when its total cost is lower. "
             "The two-sided Wilcoxon test uses only complete four-week instance sums. "
             "Missing pattern groups and tests with fewer than two instances appear as NA."]
    tables = []
    if len(summary):
        tables.append(("Savings by setting", summary.drop(columns="min_saving_pct")))
        tables.append(("Lowest pooled saving across matched settings",
                       summary.loc[summary.groupby("policy", sort=False).saving_pct.idxmin(),
                                   ["policy", "setting", "min_saving_pct"]]))
    report(folder / "sens_pconst_summary.md", "MNL sensitivity", notes, tables)


if __name__ == "__main__":
    main()

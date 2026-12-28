"""Summarize complete behavioural sensitivity settings, or the isolated --test run."""
import argparse

from common import atomic, np
from sensitivity import (INSTANCE, KEY, OUT, POLICIES, SETTINGS, TEST_SETTINGS,
                         WEEKS, grid, pd, read, write)
from scipy.stats import wilcoxon
from tabulate import tabulate

DIAGNOSTICS = ["total_demand", "served_share", "outside_share", "mean_detour", "binding_share"]


def ratio(a, b):
    return a/b if b else np.nan


def saving(panel, policy):
    return 100 * ratio((panel.SEP - panel[policy]).sum(), panel.SEP.sum())


def compare(panel, policy):
    diff = panel.SEP - panel[policy]
    weekly = diff.groupby(level="w").sum()
    paired = diff.groupby(level=INSTANCE).sum()
    nonzero = paired[paired != 0]
    p = np.nan
    if len(paired) >= 2:
        p = wilcoxon(nonzero, alternative="two-sided").pvalue if len(nonzero) else 1.
    return saving(panel, policy), p, int((weekly > 0).sum())


def validate(setting, rows, base, test):
    expected = {(*task, policy) for task in grid(setting, test) for policy in POLICIES}
    observed = set(rows[KEY + ["policy"]].itertuples(index=False, name=None))
    if len(rows) != len(expected) or observed != expected or sorted(base.w) != list(WEEKS):
        raise ValueError(f"{setting} has missing or duplicate observations. Resume evaluation first.")
    params = pd.Series(SETTINGS[setting])
    for frame, fields in ((rows, ["oracle", "surrogate", "pred"]), (base, DIAGNOSTICS)):
        if not (frame[params.index].eq(params).all().all()
                and frame.test_week.eq("feb_w" + frame.w.astype(str)).all()
                and np.isfinite(frame[fields]).all().all()):
            raise ValueError(f"Invalid inputs for {setting}")
    if not rows.n_train.eq(rows.w + 9).all():  # 10 alternate historical weeks + earlier Feb weeks
        raise ValueError(f"Incorrect training window for {setting}")


def summarize(setting, rows, base, sections):
    panel = rows.pivot(index=INSTANCE + ["w"], columns="policy", values="oracle")
    result = dict(setting=setting, **SETTINGS[setting], solver=rows.solver.iloc[0],
                  instances=len(panel)//4, **base[DIAGNOSTICS].mean().to_dict())
    for policy in POLICIES[1:]:
        pct, p, wins = compare(panel, policy)
        result.update({policy+"_pct": pct, policy+"_p": p, policy+"_weeks_won": wins})
        sections["comparisons"].append([setting, policy, pct, p, wins])
    for pattern in ("clustered", "dispersed"):
        subset = panel[panel.index.get_level_values("pattern") == pattern]
        result[pattern+"_pct"] = saving(subset, "PAIR")
    sections["headline"].append([setting, result["PAIR_pct"], result["HALF_pct"],
                                 result["PAIR_p"], result["clustered_pct"], result["dispersed_pct"],
                                 result["outside_share"], result["binding_share"]])
    for (pattern, J, B), group in panel.groupby(level=INSTANCE[:3]):
        values = [saving(group, policy) for policy in POLICIES[1:]]
        sections["cells"].append([setting, pattern, J, B, *values])
        for policy, pct in zip(POLICIES[1:], values):
            result[f"{pattern}_{J}_{B}_{policy}_pct"] = pct
    for policy in (*POLICIES, "pooled"):
        group = rows if policy == "pooled" else rows[rows.policy == policy]
        error = (group.oracle-group.surrogate) / group.oracle.replace(0, np.nan)
        calibration = ratio(group.oracle.sum(), group.pred.sum())
        metrics = dict(error_mean=error.mean(), error_q95=error.quantile(.95),
                       calibration=calibration)
        result.update({f"{policy}_{key}": value for key, value in metrics.items()})
        sections["errors"].append([setting, policy, *metrics.values()])
    for row in base.sort_values("w").itertuples():
        sections["baseline"].append([setting, row.w, *(getattr(row, col) for col in DIAGNOSTICS)])
    return result


def report(sections, solver, test):
    sample = "one paired instance" if test else "70 paired instances"
    lines = ["# Behavioural sensitivity", "",
             f"{solver} results for {sample} per setting over four February weeks.",
             "Savings are 100 × Σ(SEP − policy) / ΣSEP using oracle costs. Positive values favour the policy.",
             "The headline p-value and pattern columns refer to PAIR versus SEP. Shares are weekly averages on a 0–1 scale.", ""]
    if test:
        lines.extend(["The five-zone test schedules three jobs with one crew. "
                      "Jobs cannot overlap and a single instance gives no inferential p-value.", ""])

    def table(key, title, headers, note=""):
        lines.extend(["## " + title, ""])
        if note:
            lines.extend([note, ""])
        values = [[None if pd.isna(value) else value for value in row] for row in sections[key]]
        lines.extend([tabulate(values, headers=headers, tablefmt="github",
                               floatfmt=".6g", missingval="—"), ""])

    table("headline", "Pooled savings", ["Setting", "PAIR %", "HALF %", "p", "Clustered %",
          "Dispersed %", "Outside share", "Binding share"])
    table("comparisons", "Comparisons with SEP", ["Setting", "Policy", "Saving %", "p", "Weeks won / 4"],
          "Two-sided Wilcoxon signed-rank tests use four-week differences per instance, "
          "omitting zeros and assigning p = 1 for all ties with multiple instances. "
          "A win requires lower total cost across all instances that week.")
    table("cells", "Savings by cell", ["Setting", "Pattern", "J", "B", "PAIR %", "HALF %", "NIGHT %"])
    table("errors", "Truncation and calibration", ["Setting", "Policy", "Mean error", "95th percentile", "Σoracle / Σpred"],
          "Signed errors are (oracle − surrogate) / oracle per observation, excluding zero oracle costs. "
          "Predictions use the full training interactions for every policy. A dash marks an undefined value.")
    table("baseline", "No-closure equilibrium", ["Setting", "Week", "Demand", "Served share", "Outside share",
          "Mean detour", "Binding share"], "Mean detour is distance per unit served. Binding share counts zone-hours with μ > 0.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    test = parser.parse_args().test
    folder = OUT / "test" if test else OUT
    raw = read(folder / "sensitivity_raw.csv")
    baseline = read(folder / "sensitivity_baseline.csv")
    if raw.empty or baseline.empty:
        parser.error("Run sensitivity.py first")
    if raw.solver.nunique(dropna=False) != 1:
        parser.error("Mixed solvers. Resume with one solver before comparing settings.")
    names = TEST_SETTINGS if test else SETTINGS
    present = set(raw.setting) | set(baseline.setting)
    if present.difference(names):
        parser.error("Unexpected setting in input files")
    sections = {k: [] for k in ("headline", "comparisons", "cells", "errors", "baseline")}
    summary = []
    for setting in names:
        if setting not in present:
            print("No results for", setting)
            continue
        rows = raw[raw.setting == setting]
        base = baseline[baseline.setting == setting]
        validate(setting, rows, base, test)
        summary.append(summarize(setting, rows, base, sections))
    markdown = report(sections, raw.solver.iloc[0], test)
    write(pd.DataFrame(summary), folder / "sensitivity_summary.csv")
    path = folder / "sensitivity_summary.md"
    with atomic(path) as tmp:
        tmp.write_text(markdown, encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()

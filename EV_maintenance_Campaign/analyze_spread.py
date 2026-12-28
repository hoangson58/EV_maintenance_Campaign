"""Compare EXP spread rules on the rolling study's matched oracle outcomes."""
import argparse

from common import atomic, np
from rolling import KEY, OUT, grid, pd, read, write
from analyze_rolling import saving, signed_rank
from spread import MODELS

CELL = KEY[:3]
SEP, PAIR, HALF = "SEP_EXP", "PAIR_EXP", "HALF_EXP"
NEW = [m + "_EXP" for m in MODELS]
POLICIES = [SEP, PAIR, HALF, *NEW]
COMPARISONS = [(SEP, p) for p in POLICIES[1:]] + [(p, HALF) for p in NEW]


def matched(folder, test):
    rolling = read(folder / "rolling_raw.csv")
    spread = read(folder / "spread_raw.csv")
    bounds = read(folder / "spread_bound.csv").set_index(KEY, verify_integrity=True)
    original = rolling[rolling.scheme.eq("EXP") & rolling.policy.isin([SEP, PAIR, HALF])]
    raw = pd.concat([original, spread], ignore_index=True)
    expected = set(grid(test, 22 in bounds.index.get_level_values("t")))
    if set(bounds.index) != expected or set(raw.groupby(KEY).groups) != expected:
        raise ValueError("Incomplete or unmatched rolling, spread and bound keys")
    if raw.solver.nunique() != 1 or not bounds.solver.eq(raw.solver.iloc[0]).all():
        raise ValueError("Use the same solver for rolling and spread")
    if not raw.groupby(KEY).test_week.nunique().eq(1).all():
        raise ValueError("Test weeks disagree within a key")
    panel = raw.pivot(index=KEY, columns="policy", values=["oracle", "overlap"])
    if set(raw.policy) != set(POLICIES) or panel.isna().any().any():
        raise ValueError("Need all six EXP policies for every key")
    sep = original[original.policy.eq(SEP)].set_index(KEY)
    bounds = bounds.loc[panel.index]
    mismatches = int(bounds.sep_slots.ne(sep.slots.loc[panel.index]).sum())
    print(f"SEP slot mismatches: {mismatches}/{len(bounds)}")
    return panel.oracle[POLICIES], panel.overlap[POLICIES], bounds, mismatches


def comparisons(panel):
    rows = []
    for base, policy in COMPARISONS:
        weekly = (panel[base] - panel[policy]).groupby(level="t").sum()
        rows.append(dict(baseline=base, policy=policy, saving_pct=saving(panel[base], panel[policy]),
                         weeks_won=int((weekly > 0).sum()), weeks=len(weekly),
                         week_p=signed_rank(weekly)))
    return pd.DataFrame(rows)


def diagnostics(panel, bounds):
    gain = panel[[PAIR, HALF]].rsub(panel[SEP], axis=0)
    rows = []
    for policy, values in gain.items():
        row = dict(policy=policy, n=len(values),
                   share_le_bound=values.le(bounds.g_test.clip(lower=0)).mean())
        for name in ("g_test", "g_train", "sep_overlap"):
            x = bounds[name]
            row["rho_" + name] = (values.corr(x, method="spearman")
                                  if min(values.nunique(), x.nunique()) > 1 else np.nan)
        rows.append(row)
    # Keep equal masses together even when a quantile boundary falls on a tie.
    mass = bounds.g_train
    bins = pd.qcut(mass, 5, labels=False, duplicates="drop").fillna(0).astype(int) + 1
    groups = gain.assign(g_train=mass).groupby(bins.rename("quintile"))
    means = groups.mean()
    means.insert(0, "n", groups.size())
    return pd.DataFrame(rows), means.reset_index()


def markdown(table):
    try:
        return table.to_markdown(index=False, floatfmt=".6g")
    except ImportError:
        # This Anaconda environment has tabulate 0.8.10, below pandas' minimum.
        from tabulate import tabulate
        return tabulate(table, headers="keys", showindex=False, tablefmt="pipe", floatfmt=".6g")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    folder = OUT / "test" if args.test else OUT
    panel, overlap, bounds, mismatches = matched(folder, args.test)
    checks, quintiles = diagnostics(panel, bounds)
    cells = []
    for key, group in panel.groupby(level=CELL):
        cells.append(comparisons(group).assign(**dict(zip(CELL, key))))
    cell_stats = pd.concat(cells, ignore_index=True)
    tables = [
        ("pooled", "Pooled oracle savings", comparisons(panel)),
        ("cell", "Oracle savings by cell", cell_stats[CELL + ["baseline", "policy", "saving_pct"]]),
        ("overlap", "Mean linked overlaps by cell", overlap.groupby(level=CELL).mean().reset_index()),
        ("prop1", "Proposition 1 diagnostics", checks),
        ("quintile", "Mean oracle gain (RMB) by training mass quintile", quintiles)]
    header = f"""# Rolling EXP anti-overlap study

{len(panel)} instance-weeks across {panel.index.get_level_values('t').nunique()} test weeks.
SEP slot mismatches were {mismatches} of {len(panel)}. Costs use rolling SEP even for ties.
Interaction masses use the re-solved SEP schedule.

Savings (%) = 100 × Σ(baseline cost − policy cost) / Σ(baseline cost).
A win means lower total oracle cost that week. week_p is the unadjusted two-sided
Wilcoxon signed-rank p-value on weekly differences.

Gain is rolling SEP minus policy oracle cost. rho denotes Spearman correlation.
share_le_bound counts the fraction of instance-weeks with gain at most max(g_test, 0).
This is an empirical check on held-out oracle costs. Tied masses may reduce the number
of quintiles. Only populated groups appear. NaN means unavailable."""
    parts = [header]
    for _, title, table in tables:
        parts.extend(["## " + title, markdown(table)])
    summary = pd.concat([df.assign(section=name) for name, _, df in tables], ignore_index=True)
    summary["sep_slot_mismatches"] = mismatches
    write(summary, folder / "spread_summary.csv")
    with atomic(folder / "spread_summary.md") as tmp:
        tmp.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Summarize complete rolling experiments. Use --test for results_saa/test."""
import argparse

from common import atomic, np
from rolling import INSTANCE, KEY, OUT, POLICIES, SCHEMES, grid, pd, read, write
import matplotlib.pyplot as plt
from scipy.stats import wilcoxon
from tabulate import tabulate


def saving(base, other):
    return 100 * (base - other).sum() / base.sum() if base.sum() else np.nan


def signed_rank(diff):
    if len(diff) < 2:
        return np.nan
    nonzero = diff[diff != 0]
    return wilcoxon(nonzero, alternative="two-sided").pvalue if len(nonzero) else 1.


def compare(panel, base, other):
    diff = panel[base] - panel[other]
    weeks = diff.groupby(level="t").sum()
    instances = diff.groupby(level=INSTANCE).sum()
    return dict(baseline=base, policy=other, saving_pct=saving(panel[base], panel[other]),
                weeks=len(weeks), week_win_share=(weeks > 0).mean(), week_p=signed_rank(weeks),
                instances=len(instances), instance_p=signed_rank(instances))


def timeseries(panel, labels):
    rng = np.random.default_rng(2026)
    rows = []
    for t, g in panel.groupby(level="t"):
        base, pair = g.SEP_EXP.to_numpy(), g.PAIR_EXP.to_numpy()
        ix = rng.integers(len(g), size=(10000, len(g)))
        samples = 100 * (base-pair)[ix].sum(1) / base[ix].sum(1)
        lo, hi = np.quantile(samples, [.025, .975])
        rows.append(dict(t=t, test_week=labels[t], n_train=t, pair_pct=saving(base, pair),
                         ci_low=lo, ci_high=hi, night_pct=saving(base, g.NIGHT.to_numpy())))
    return pd.DataFrame(rows)


def errors(g):
    e = g.error
    return dict(rows=len(g), mean=e.mean(), median=e.median(),
                q05=e.quantile(.05), q95=e.quantile(.95))


def summarize(raw, panel):
    main, cells = [], []
    for scheme in SCHEMES:
        base = "SEP_" + scheme
        for model in ("PAIR", "HALF"):
            other = model + "_" + scheme
            main.append(compare(panel, base, other))
            for key, g in panel.groupby(level=INSTANCE[:3]):
                cells.append(dict(zip(INSTANCE[:3], key), baseline=base, policy=other,
                                  saving_pct=saving(g[base], g[other])))
    recency = [compare(panel, m+"_EXP", m+"_"+s)
               for m in ("SEP", "PAIR") for s in ("WIN6", "EWMA")]
    labels = raw.groupby("t").test_week.first()
    valid = raw[np.isfinite(raw.surrogate) & raw.oracle.ne(0)].copy()
    valid["error"] = (valid.oracle - valid.surrogate) / valid.oracle
    calibration = raw.groupby("policy")[["oracle", "pred"]].sum()
    calibration["ratio"] = calibration.oracle / calibration.pred.replace(0, np.nan)
    sections = {
        "Main comparisons": pd.DataFrame(main),
        "Savings by cell": pd.DataFrame(cells),
        "Weekly savings versus SEP_EXP": timeseries(panel, labels),
        "Recency versus expanding window": pd.DataFrame(recency),
        "Truncation overall": pd.DataFrame([errors(valid)]),
    }
    for col in ("J", "overlap"):
        sections["Truncation by " + col] = pd.DataFrame(
            [{col: k, **errors(g)} for k, g in valid.groupby(col)])
    sections["Calibration"] = calibration.reset_index()
    return sections


def plot(series, path):
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    x = series.t.to_numpy()
    ax.axhline(0, lw=.9, color="0.6")
    ax.fill_between(x, series.ci_low.to_numpy(), series.ci_high.to_numpy(),
                    color="#297ba3", alpha=.2, label="95% bootstrap CI")
    if len(x) == 1:
        ax.vlines(x, series.ci_low, series.ci_high, color="#297ba3", lw=3)
    ax.plot(x, series.pair_pct, "o-", color="#125479", label="PAIR_EXP vs SEP_EXP")
    ax.set(xticks=x, xlabel="Test week index", ylabel="Oracle cost saving (%)")
    ax.grid(axis="y", alpha=.2)
    right = ax.twinx()
    right.plot(x, series.n_train, "s--", ms=4, color="#b45623", label="Training weeks")
    right.set_ylabel("Training weeks", color="#b45623")
    right.set_ylim(0, max(x)*1.15)
    ax.legend(handles=[*ax.get_legend_handles_labels()[0], *right.lines],
              loc="lower center", bbox_to_anchor=(.5, 1), ncol=3, frameon=False)
    with atomic(path) as tmp:
        fig.savefig(tmp, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    test = parser.parse_args().test
    folder = OUT / "test" if test else OUT
    raw = read(folder / "rolling_raw.csv")
    if raw.empty:
        parser.error("Run rolling.py first")
    panel = raw.pivot(index=KEY, columns="policy", values="oracle")
    if (set(panel.columns) != POLICIES or not np.isfinite(panel.values).all()
            or set(panel.index) != set(grid(test, 22 in raw.t.values))
            or raw.solver.nunique() != 1 or raw.groupby("t").test_week.nunique().max() != 1):
        parser.error("Incomplete or mixed rolling panel. Resume rolling.py first.")
    sections = summarize(raw, panel)
    report = ["# Rolling-origin evaluation" + (" (test run)" if test else ""),
              f"{raw.solver.iloc[0]} · {raw.t.nunique()} test weeks · "
              f"{len(raw[INSTANCE].drop_duplicates())} instances · {len(raw)} schedules",
              "Positive savings mean lower oracle cost. Percentages use total paired savings "
              "divided by total baseline cost. Week wins count strictly positive totals.",
              "Two-sided Wilcoxon p-values use paired differences summed within each week "
              "or instance. Zeros are dropped, all ties give p = 1, and fewer than two "
              "groups give no test. P-values are unadjusted and exploratory because "
              "successive weeks can remain dependent.",
              "Weekly PAIR_EXP intervals use 10,000 paired instance bootstrap samples. "
              "Training counts refer to EXP. NIGHT predictions also use EXP.",
              "Truncation errors are (oracle − surrogate) / oracle for finite surrogates "
              "and nonzero oracle costs. Calibration is total oracle divided by total prediction.",
              "![Weekly savings](rolling_timeseries.png)"]
    for title, table in sections.items():
        report.extend(["## " + title, tabulate(table.fillna(""), headers="keys",
                       showindex=False, tablefmt="pipe", floatfmt=".5g")])
    plot(sections["Weekly savings versus SEP_EXP"], folder / "rolling_timeseries.png")
    write(pd.concat([v.assign(section=k) for k, v in sections.items()], ignore_index=True),
          folder / "rolling_summary.csv")
    with atomic(folder / "rolling_summary.md") as tmp:
        tmp.write_text("\n\n".join(report) + "\n", encoding="utf-8")
    print(folder / "rolling_summary.md")


if __name__ == "__main__":
    main()

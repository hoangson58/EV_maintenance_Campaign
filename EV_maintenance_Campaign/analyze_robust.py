"""Seed-paired out-of-sample comparisons for robust_saa.py."""
import argparse

from run_saa import OUT, atomic, np, pd, read, write
from robust_saa import KAPPAS, POLICIES, S, SIZES
from scipy.stats import t, wilcoxon

CELL = ["pattern", "J", "B"]
WEEKS = [f"week{i}" for i in range(1,5)]
WEEKLY = ("K1", "CV", "CVAR")


def savings(base, candidate):
    if (base == 0).any():
        raise ValueError("Percentage saving is undefined for zero K0 cost")
    return 100*(base-candidate)/base


def paired(values):
    mean = values.mean()
    half = (t.ppf(.975,len(values)-1)*values.std(ddof=1)/np.sqrt(len(values))
            if len(values)>1 else np.nan)
    p = wilcoxon(values, alternative="two-sided").pvalue if np.any(values) else 1.
    return dict(saving_pct=mean, ci_low=mean-half, ci_high=mean+half,
                wilcoxon_p=p, win_share=(values>0).mean())


def table(lines, title, headers, rows):
    lines.extend([f"### {title}", "", "| " + " | ".join(headers) + " |",
                  "|" + "---|"*len(headers)])
    for row in rows:
        lines.append("| " + " | ".join(map(str,row)) + " |")
    lines.append("")


def analyze(raw):
    if raw.empty:
        raise ValueError("No robust schedules found")
    if not (raw.W.eq(1) & raw.delta.eq(0)).all():
        raise ValueError("Expected density grid W=1, delta=0")
    lines = ["# Robust SAA results", "",
             "Savings are seed averages of 100 × (K0 − policy) / K0. Positive values favor the policy.",
             "Intervals use paired seed differences in percent and Student’s t distribution. "
             "Wilcoxon tests are two-sided with p = 1 for all ties. Wins exclude ties.",
             "The learning curve reports mean February costs and absolute PAIR − SEP differences.", ""]
    output = []
    for cell, group in raw.groupby(CELL):
        wide = group.pivot(index="seed", columns="policy", values=["cost_out",*WEEKS])
        if set(group.policy)!=set(POLICIES) or not np.isfinite(wide.to_numpy()).all():
            raise ValueError(f"Incomplete policy comparisons for {cell}")
        cost = wide["cost_out"]
        choices = group.loc[group.policy=="CV","cv_kappa"]
        if not choices.isin(KAPPAS).all():
            raise ValueError(f"Invalid CV weights for {cell}")
        lines.extend([f"## {cell[0]}, J = {cell[1]}, B = {cell[2]} ({len(cost)} seeds)", ""])
        rows = {}
        comparisons = []
        for policy in POLICIES:
            stats = paired(savings(cost.K0,cost[policy]))
            row = dict(zip(CELL,cell), policy=policy, seeds=len(cost),
                       mean_cost_out=cost[policy].mean(), **stats)
            rows[policy] = row
            interval = (f"[{row['ci_low']:.4f}, {row['ci_high']:.4f}]"
                        if len(cost)>1 else "Unavailable")
            comparisons.append([policy, f"{row['mean_cost_out']:.4f}", f"{row['saving_pct']:.4f}",
                                interval, f"{row['wilcoxon_p']:.5g}", f"{row['win_share']:.1%}"])
        table(lines, "Savings relative to K0", ["Policy","Mean cost","Saving (%)","95% CI (%)",
                                                "Wilcoxon p","Win share"], comparisons)
        distribution = []
        for k in KAPPAS:
            count = int((choices==k).sum())
            rows["CV"][f"cv_count_{k:g}"] = count
            distribution.append([f"{k:g}", count, f"{count/len(cost):.1%}"])
        table(lines, "CV selections", ["κ","Seeds","Share"], distribution)
        weekly = []
        for policy in WEEKLY:
            values = [savings(wide[w].K0,wide[w][policy]).mean() for w in WEEKS]
            rows[policy].update({w+"_saving_pct":v for w,v in zip(WEEKS,values)})
            weekly.append([policy, *[f"{v:.4f}" for v in values]])
        table(lines, "Weekly savings relative to K0 (%)", ["Policy",*WEEKS], weekly)
        curve = []
        for n in (*SIZES,S):
            sep, pair = ("K0","K1") if n==S else (f"SEP_S{n}",f"PAIR_S{n}")
            gap = (cost[pair]-cost[sep]).mean()
            rows[sep]["n"] = rows[pair]["n"] = n
            rows[pair].update(sep_cost_out=cost[sep].mean(), pair_cost_out=cost[pair].mean(),
                              pair_minus_sep=gap)
            curve.append([n,f"{cost[sep].mean():.4f}",f"{cost[pair].mean():.4f}",f"{gap:.4f}"])
        table(lines, "Learning curve", ["Scenarios","SEP","PAIR","PAIR − SEP"], curve)
        output.extend(rows.values())
    return pd.DataFrame(output), "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    folder = OUT / "test" if args.test else OUT
    summary, markdown = analyze(read(folder / "robust_raw.csv"))
    write(summary, folder / "robust_summary.csv")
    with atomic(folder / "robust_summary.md") as tmp:
        tmp.write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()

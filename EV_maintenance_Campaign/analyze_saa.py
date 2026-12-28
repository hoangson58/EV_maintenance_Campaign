"""Seed-paired February comparisons and realized tactical regret."""
from common import FIG, atomic, np
from run_saa import OUT, read, write, pd
from tactical_saa import decisions
from scipy.stats import t, wilcoxon
import matplotlib.pyplot as plt

COMPARISONS = [("PAIR_SAA","SEP_SAA"), ("SEP_SAA","SEP_MEAN"),
               ("PAIR_SAA","PAIR_MEAN"), ("PAIR_SAA","NIGHT")]
CELL = ["solver","pattern","J","B"]
EPS = 1e-8


def density(raw):
    rows = []
    for cell, g in raw.groupby(CELL):
        for candidate, reference in COMPARISONS:
            a, b = [g[g.policy.eq(p)].set_index("seed").sort_index()
                    for p in (candidate,reference)]
            assert a.index.is_unique and a.index.equals(b.index) and len(a)
            cols = [f"week{i}" for i in range(1,5)]
            weekly = b[cols]-a[cols]
            diff = b.cost_out-a.cost_out
            np.testing.assert_allclose(weekly.mean(axis=1),diff,atol=EPS)
            pct = (100*diff/b.cost_out.where(b.cost_out>EPS)).dropna()
            n, mean = len(pct), pct.mean()
            half = t.ppf(.975,n-1)*pct.sem() if n>1 else np.nan
            nz = diff[diff.abs()>EPS]
            p = wilcoxon(nz,alternative="two-sided").pvalue if len(nz) else 1.
            rows.append(dict(zip(CELL,cell), comparison=f"{candidate} vs {reference}",
                density=a.rho_dens.iloc[0], n=len(a), n_pct=n, mean_pct=mean,
                lo=mean-half, hi=mean+half, p=p, mean_rmb=diff.mean(),
                wins=(diff>EPS).sum(), weeks_won=(weekly>EPS).to_numpy().sum(),
                weeks_n=weekly.size))
    return pd.DataFrame(rows)


def tactical(raw):
    d = decisions(raw)
    group = ["solver","delta","c_crew","planner"]
    choices = d.groupby(group+["B","W"]).size().rename("count").reset_index()
    choices["frequency"] = choices["count"]/choices.groupby(group)["count"].transform("sum")
    regret = d.groupby(group).agg(n=("seed","size"), min_options=("alternatives","min"),
        mean_regret=("regret_out","mean"), max_regret=("regret_out","max"),
        mean_realized=("total_out","mean")).reset_index()
    disruption = raw.groupby(["solver","delta","W","B","policy"]).agg(
        n=("seed","size"), predicted=("saa_pred","mean"), realized=("cost_out","mean")).reset_index()
    return dict(decisions=d, choices=choices, regret=regret, disruption=disruption)


def save(fig, folder, name):
    for ext in ("png","pdf"):
        with atomic(folder / f"saa_{name}.{ext}") as tmp:
            fig.savefig(tmp,dpi=200,bbox_inches="tight")
    plt.close(fig)


def plot_density(df, folder):
    fig, axes = plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for ax,(label,group) in zip(axes.flat,df.groupby("comparison",sort=False)):
        ax.axhline(0,color=".65",lw=.8)
        for i,((pattern,solver),g) in enumerate(group.groupby(["pattern","solver"])):
            x = g.density.to_numpy()*(1+.025*i)
            ax.scatter(x,g.mean_pct,label=f"{pattern} ({solver})",color=f"C{i}",s=24)
            valid = g.lo.notna()
            ax.vlines(x[valid],g.lo[valid],g.hi[valid],color=f"C{i}",alpha=.65)
        ax.set(xscale="log",title=label,xlabel="Jobs / available crew slots",
               ylabel="February savings (%)")
        ax.legend(fontsize=8)
    fig.suptitle("Mean paired savings with 95% intervals · points offset by group")
    save(fig,folder,"value_vs_density")


def plot_tactical(df, folder):
    deltas = sorted(df.delta.unique())
    horizons = sorted(df.W.unique())
    fig, axes = plt.subplots(len(deltas),len(horizons),squeeze=False,
        figsize=(4*len(horizons),3.6*len(deltas)),layout="constrained")
    for i,delta in enumerate(deltas):
        for j,w in enumerate(horizons):
            ax = axes[i,j]
            group = df[(df.delta==delta)&(df.W==w)]
            for (policy,solver),g in group.groupby(["policy","solver"]):
                ax.plot(g.B,g.realized,"o-",label=f"{policy} ({solver})")
            ax.set(title=f"δ = {delta} · W = {w}",xlabel="Crews (B)",xticks=sorted(group.B.unique()))
            if not j:
                ax.set_ylabel("February disruption (RMB)")
            if len(group):
                ax.legend(fontsize=8)
    save(fig,folder,"tactical")


def table(frame):
    def fmt(v):
        if pd.isna(v):
            return "—"
        return f"{v:.5g}" if isinstance(v,float) else str(v)
    return "\n".join(["| "+" | ".join(frame.columns)+" |","|---"*len(frame.columns)+"|",
        *["| "+" | ".join(map(fmt,row))+" |" for row in frame.itertuples(index=False,name=None)]])


def main(folder=OUT, figures=FIG):
    lines = ["# Historical-week SAA", "",
        "Results cover completed instances only. Training uses complete Monday weeks before February "
        "2023 excluding the two Spring Festival weeks. Each scenario uses the common margin profile. "
        "The MILP averages singleton costs and pair interactions across weeks before optimization."]
    scenarios = read(OUT.parent/"tables_saa/scenarios.csv")
    if len(scenarios):
        from common import Data
        data = Data()
        eligible = np.load(OUT.parent/"tables_v2/eligible.npy")
        above = data.demand168[:,eligible] > data.capacity[eligible]
        lines.extend(["## Demand and capacity",
            f"The mean profile exceeds capacity in {above.sum()} of {above.size} eligible zone-hours "
            f"({above.mean():.3%}). Historical shares range from {scenarios.saturation.min():.2%} "
            f"to {scenarios.saturation.max():.2%}. The weeks starting January 16 and 23 were excluded. "
            "Total ratios use planning demand across all zones. Saturation is a fraction.",
            table(scenarios)])
    if not (folder/"density_raw.csv").exists() and not (folder/"tactical_raw.csv").exists():
        lines.extend(["## Run status", "Production grids have not been run. "
            "The [offline smoke test](test/summary.md) covers five zones and one training week only. "
            "Run the grids and rerun analyze_saa.py for production estimates."])
    raw = read(folder/"density_raw.csv")
    if len(raw):
        df = density(raw)
        write(df,folder/"density_summary.csv")
        plot_density(df,figures)
        lines.extend(["## February density comparisons",
            "Each seed contributes one paired observation averaged over four replays. Positive savings "
            "favor the first policy. Percentages divide the cost difference by the reference cost "
            "when it exceeds 1e-8 RMB. Intervals use Student’s t across seeds. Two-sided Wilcoxon "
            "tests use paired RMB differences with ties within 1e-8 removed (all ties give p = 1). "
            "Week wins count individual instance-weeks. Missing intervals indicate fewer than two ratios.",
            table(df)])
    trunc = read(folder/"truncation.csv")
    lines.extend(["## In-sample truncation", "Error is pairwise prediction minus mean full-oracle cost.",
                  table(trunc.drop(columns="slots")) if len(trunc) else "No truncation checks recorded."])
    raw = read(folder/"tactical_raw.csv")
    if len(raw):
        outputs = tactical(raw)
        plot_tactical(outputs["disruption"],figures)
        lines.extend(["## Tactical decisions",
            "Each planner minimizes pairwise SAA disruption plus delay and crew cost over its own schedules. "
            "Regret compares its realized total over February weeks 1 through W with the lowest realized "
            "total across both policies and all available crew and horizon choices for that seed and price. "
            "Amounts are in RMB. The disruption table excludes delay and crew costs."])
        for name,frame in outputs.items():
            write(frame,folder/(name+".csv"))
            if name!="decisions":
                lines.extend(["### "+name.title(),table(frame)])
    folder.mkdir(exist_ok=True)
    with atomic(folder/"summary.md") as tmp:
        tmp.write_text("\n\n".join(lines)+"\n",encoding="utf8")


if __name__ == "__main__":
    main()

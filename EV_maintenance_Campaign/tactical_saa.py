"""Choose crews and horizon. Each planner scores alternatives with its own model:
SEP_SAA uses the separable SAA prediction, PAIR_SAA the pairwise SAA prediction."""
from tactical_v2 import grid
from run_saa import OUT, SAA, launch, pd, write


def decisions(raw):
    rows = []
    for (solver, delta, seed), group in raw.groupby(["solver","delta","seed"]):
        g = group.sort_values(["B","W","policy"]).reset_index(drop=True)
        assert all(set(x.policy)==SAA and len(x)==2 for _,x in g.groupby(["B","W"]))
        for price in (0,100,250,500,1000,2000):
            fixed = g.delay + price*g.crew_weeks
            own = g.sep_saa_pred.where(g.policy.eq("SEP_SAA"), g.saa_pred)
            predicted = own + fixed
            realized = g.cost_out + fixed
            best = realized.idxmin()
            oracle = g.loc[best]
            for planner in sorted(SAA):
                choice = predicted[g.policy.eq(planner)].idxmin()
                r = g.loc[choice]
                rows.append(dict(solver=solver, seed=seed, delta=delta, c_crew=price,
                    alternatives=len(g)//2, planner=planner, B=r.B, W=r.W,
                    disruption_pred=r.saa_pred, disruption_out=r.cost_out,
                    delay=r.delay, crew=price*r.crew_weeks, total_pred=predicted[choice],
                    total_out=realized[choice], oracle_B=oracle.B, oracle_W=oracle.W,
                    oracle_policy=oracle.policy, oracle_total=realized[best],
                    regret_out=realized[choice]-realized[best]))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    write(decisions(launch(grid,False)), OUT / "decisions.csv")

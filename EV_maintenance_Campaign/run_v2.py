"""Shared density and tactical experiment driver."""
import argparse
import multiprocessing as mp
from itertools import combinations, product
from time import perf_counter
from common import Data, ROOT, atomic, np
import pandas as pd
from evaluate_v2 import week_cost
from instances import jobs

OUT = ROOT / "results_v2"
TABLES = ROOT / "tables_v2"
KEY = ["pattern", "J", "B", "seed", "W", "delta"]


def grid(quick=False):
    for p, J, B, seed in product(("clustered","dispersed"), (10,20,40,80,160),
                                 (2,4,8), range(20)):
        if J <= .75*42*B and (not quick or
                (p == "clustered" and J in (20,80) and B == 4 and seed < 2)):
            yield p, J, B, seed, 1, 0


def tables():
    with np.load(TABLES / "singletons.npz") as s, np.load(TABLES / "pairs.npz") as p:
        d, q, values = s["d"], s["Q_z"], p["I"]
        assert s["converged"].all() and p["converged"].all()
        assert np.isfinite(d).all() and np.isfinite(values).all()
        np.testing.assert_array_equal(q, p["Q_z"])
        np.testing.assert_array_equal(s["keys"].ravel(), np.arange(len(d)))
        pairs = dict(zip(map(tuple, p["keys"]), values))
    return np.load(TABLES / "eligible.npy"), d, q, pairs


def init(use_highs, is_density):
    global data, tabs, offline, density
    data, tabs = Data(), tables()
    offline, density = use_highs, is_density


def solve(linear, edges, B):
    def both(optimize, env):
        sep = optimize(env, linear, edges, B)
        pair = optimize(env, linear, edges, B, sep[0])
        return {"SEP": sep, "PAIR": pair}

    if offline:
        from offline import optimize
        return both(optimize, None)
    import gurobipy as gp
    from solve import optimize
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag", 0)
        env.start()
        return both(optimize, env)


def run(instance):
    start = perf_counter()
    pattern, J, B, seed, W, delta = instance
    eligible, d, q, pairs = tabs
    zones = jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    edges = []
    for j, k in combinations(range(J), 2):
        key = tuple(sorted((zones[j], zones[k])))
        if key in pairs:
            edges.append((j, k, np.tile(pairs[key], W)))
    linear = np.tile(d[zones], (1,W)) + delta * (np.arange(42*W)/42)
    tic = perf_counter()
    schedules = solve(linear, edges, B)
    if density:
        order = np.argsort(data.demand168.reshape(42,-1).sum(1), kind="stable")
        schedules["NIGHT"] = np.random.default_rng(seed).permutation(order.repeat(B)[:J]), {}
    solved = perf_counter()
    rows = []
    for policy, (slots, stats) in schedules.items():
        before = perf_counter()
        assert slots.shape == (J,) and ((0 <= slots) & (slots < 42*W)).all()
        peak = np.bincount(slots).max()
        assert peak <= B
        overlaps = [c[slots[j]] for j,k,c in edges if slots[j] == slots[k]]
        sep = d[zones, slots % 42].sum()
        pair = sep + sum(overlaps)
        delay = delta * (slots.sum()/42)
        prediction = pair if policy == "PAIR" else sep
        if stats:
            np.testing.assert_allclose(stats["objective"], prediction+delay, rtol=1e-6, atol=1e-5)
        reduction = np.zeros((42*W, len(data.capacity)))
        reduction[slots, zones] = q[zones]
        costs = week_cost(data, reduction.repeat(4, axis=0), density=density)
        rows.append(dict(policy=policy, **stats, **costs, delay=delay, crew_weeks=B*W,
                         sep_pred=sep, pair_pred=pair, trunc_error=pair-costs["cost_in"],
                         overlap=len(overlaps), max_jobs=peak, slots=" ".join(map(str,slots)),
                         zones=" ".join(map(str,data.zones[zones])), eval_wall=perf_counter()-before))
    end = perf_counter()
    return pd.DataFrame(rows).assign(**dict(zip(KEY, instance)), rho_dens=J/(42*W*B),
        solver="HiGHS" if offline else "Gurobi", solve_seconds=solved-tic,
        evaluation_seconds=end-solved, instance_seconds=end-start)


def launch(name, generate):
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{name}_raw.csv"
    raw = pd.read_csv(path, float_precision="round_trip") if path.exists() else pd.DataFrame()
    density_run = name == "density"
    policies = {"SEP","PAIR","NIGHT"} if density_run else {"SEP","PAIR"}
    done = set()
    if len(raw):
        for key, group in raw.groupby(KEY):
            if (len(group) == len(policies) and set(group.policy) == policies
                    and group.solver.nunique() == 1 and
                    (args.offline or group.solver.eq("Gurobi").all())):
                done.add(key)
    pending = [k for k in generate(args.quick) if k not in done]
    print("Pending", len(pending), flush=True)
    if not pending:
        return
    tables()
    workers = max(1, (mp.cpu_count()-2)//2)
    with mp.Pool(min(workers,len(pending)), init, (args.offline, density_run)) as pool:
        for batch in pool.imap_unordered(run, pending):
            raw = pd.concat([raw,batch], ignore_index=True).drop_duplicates(KEY+["policy"], keep="last")
            with atomic(path) as tmp:
                raw.to_csv(tmp, index=False)
            print(batch[KEY+["policy","runtime","solve_seconds","evaluation_seconds",
                             "cost_in","cost_out","gap"]].to_string(index=False), flush=True)


if __name__ == "__main__":
    launch("density", grid)

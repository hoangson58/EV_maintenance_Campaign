"""Rolling EXP schedules with three time-invariant linked-job penalties."""
import argparse
from itertools import combinations
import multiprocessing as mp

import rolling
from common import np
from evaluate_v2 import _cost
from robust_saa import costs
from rolling import KEY, grid, training
from run_saa import OUT, pd, read, reduction, v2, write

MODELS = ("NOOVL", "UNIF", "PCONST")
POLICIES = {model + "_EXP" for model in MODELS}


def run(task):
    if isinstance(rolling.state, Exception):
        raise rolling.state
    data, tabs, dates, sources = rolling.state
    pattern, J, B, seed, t = task
    eligible, _, q, _ = tabs["SAA"]
    zones = v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = []
    for a, b in combinations(range(J), 2):
        idx = tabs["index"].get(tuple(sorted((zones[a], zones[b]))))
        if idx is not None:
            links.append((a, b, idx))
    j, k, ix = np.asarray(links, dtype=int).reshape(-1, 3).T
    ends = np.array([j, k])
    D, I = tabs["D"][:t+1, zones], tabs["I"][:t+1, ix]
    scheme, n, d, interactions = next(x for x in training(t, D, I) if x[0] == "EXP")
    pi = tabs["I"][:t].mean()
    if not np.isfinite(pi) or pi <= 0:
        raise ValueError(f"Invalid global penalty at t={t}: {pi}")
    penalties = {"NOOVL": np.full(len(ix), 1e4), "UNIF": np.full(len(ix), pi),
                 "PCONST": interactions.mean(axis=1)}
    meta = dict(zip(KEY, task), solver="HiGHS" if v2.offline else "Gurobi")
    cache, rows = {}, []
    bound = None
    for model in MODELS:
        edges = [(a, b, np.full(42, c)) for (a, b), c in zip(ends.T, penalties[model])]
        plans = v2.solve(d, edges, B)
        if bound is None:
            sep = plans["SEP"][0]
            e = np.flatnonzero(sep[j] == sep[k])
            s = sep[j[e]]
            mass = interactions[e, s]
            bound = dict(meta, sep_slots=" ".join(map(str, sep)), sep_overlap=len(e),
                         g_train=mass.sum(), g_test=I[t, e, s].sum(),
                         sep_pos_train=mass.clip(min=0).sum())
        slots, stats = plans["PAIR"]
        assert slots.shape == (J,) and ((0 <= slots) & (slots < 42)).all()
        assert np.bincount(slots).max() <= B
        overlap = slots[j] == slots[k]
        obj = d[np.arange(J), slots].sum() + penalties[model][overlap].sum()
        np.testing.assert_allclose(stats["objective"], obj, rtol=1e-6, atol=1e-5)
        key = t, tuple(slots)
        if key not in cache:
            cache[key] = _cost(data, sources[t], reduction(zones, slots, q, 1))[0]
        rows.append(dict(meta, W=1, delta=0, test_week=dates[t], n_train=n,
                         policy=model+"_EXP", model=model, scheme=scheme, oracle=cache[key],
                         surrogate=costs(D[t], I[t], ends, slots),
                         pred=costs(d, interactions, ends, slots), overlap=overlap.sum(),
                         slots=" ".join(map(str, slots)), penalty_obj=stats["objective"], **stats))
    return task, pd.DataFrame(rows), pd.DataFrame([bound])


def batches(path):
    df = read(path)
    return dict(tuple(df.groupby(KEY))) if len(df) else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    feb = all(map(rolling.complete, rolling.FEB))
    if not feb:
        if not args.test:
            parser.error("Run tables_feb.py first to complete all four February tables")
        print("Skipping t=22. Full February tables required.", flush=True)
    folder = OUT / "test" if args.test else OUT
    folder.mkdir(parents=True, exist_ok=True)
    path, bp = folder / "spread_raw.csv", folder / "spread_bound.csv"
    raw, bounds = batches(path), batches(bp)
    solver = "HiGHS" if args.offline else "Gurobi"
    done = {key for key, g in raw.items() if len(g) == len(POLICIES)
            and set(g.policy) == POLICIES and g.solver.eq(solver).all()
            and key in bounds and len(bounds[key]) == 1 and bounds[key].solver.eq(solver).all()}
    pending = [task for task in grid(args.test, feb) if task not in done]
    print("Pending", len(pending), flush=True)
    if not pending:
        return
    workers = min(len(pending), max(1, (mp.cpu_count()-2)//2))
    with mp.Pool(workers, rolling.init, (args.offline, feb)) as pool:
        for i, (task, batch, bound) in enumerate(pool.imap_unordered(run, pending), 1):
            raw[task], bounds[task] = batch, bound
            write(pd.concat(bounds.values(), ignore_index=True), bp)
            write(pd.concat(raw.values(), ignore_index=True), path)
            print(f"{i}/{len(pending)} {task} {solver}", flush=True)


if __name__ == "__main__":
    main()

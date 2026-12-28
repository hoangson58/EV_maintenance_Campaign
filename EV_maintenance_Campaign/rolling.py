"""Rolling one-week oracle evaluation.

--test uses the full historical tables. It skips t=22 unless all four full
February tables are complete. Five-zone test tables cannot cover 20 or 80 jobs.
"""
import argparse
from itertools import combinations
import multiprocessing as mp

from common import Data, np
from evaluate_v2 import _cost
import robust_saa
from run_saa import OUT, TABLE, pd, read, reduction, v2, write

CELLS = [("clustered", 20, 4), ("clustered", 40, 4), ("clustered", 80, 4),
         ("clustered", 80, 8), ("clustered", 160, 8), ("dispersed", 80, 8),
         ("dispersed", 160, 8)]
SCHEMES = ("EXP", "WIN6", "EWMA")
POLICIES = {f"{m}_{s}" for s in SCHEMES for m in ("SEP", "PAIR", "HALF")} | {"NIGHT"}
INSTANCE = ["pattern", "J", "B", "seed"]
KEY = INSTANCE + ["t"]
FEB = [TABLE / f"feb_{w}.npz" for w in range(1, 5)]


def grid(test, feb):
    cells = (CELLS[0], CELLS[3]) if test else CELLS
    weeks = ((6, 22) if feb else (6,)) if test else range(6, 23)
    return [(*cell, seed, t) for cell in cells for seed in range(1 if test else 10)
            for t in weeks]


def load(feb):
    data = Data()
    tabs = robust_saa.load()
    eligible, _, q, _ = tabs["SAA"]
    with np.load(TABLE / "scenarios.npz") as a:
        np.testing.assert_array_equal(a["zones"], data.zones)
        dates = a["week_starts"].tolist()
        assert len(dates) == len(a["demand"]) == 19 and dates == sorted(set(dates))
        data.sources.extend((profile, data.margin168) for profile in a["demand"])
    sources = [*range(5, 24), 1, 2, 3, 4]
    if feb:
        ds, interactions = [tabs["D"]], [tabs["I"]]
        for w, path in enumerate(FEB, 1):
            dates.append(f"feb_w{w}")
            with np.load(path) as a:
                assert a["complete"] and a["week_start"] == dates[-1], path
                np.testing.assert_array_equal(a["eligible"], eligible)
                np.testing.assert_array_equal(a["Q_z"], q)
                np.testing.assert_array_equal(a["keys"], list(tabs["index"]))
                assert np.isfinite(a["d"][eligible]).all() and np.isfinite(a["I"]).all()
                ds.append(a["d"][None])
                interactions.append(a["I"][None])
        tabs["D"], tabs["I"] = np.concatenate(ds), np.concatenate(interactions)
    return data, tabs, dates, sources


def init(offline, feb):
    global state
    v2.offline = offline
    # Raise in the task so a bad input cannot trigger endless worker respawns.
    try:
        state = load(feb)
    except Exception as exc:
        state = exc


def training(t, D, I):
    assert 6 <= t < len(D)
    for scheme in SCHEMES:
        n = 6 if scheme == "WIN6" else t
        weights = np.exp2(-np.arange(n-1, -1, -1)/4) if scheme == "EWMA" else np.ones(n)
        weights /= weights.sum()
        d, interactions = (np.tensordot(weights, a[t-n:t], axes=1) for a in (D, I))
        yield scheme, n, d, interactions


def run(task):
    if isinstance(state, Exception):
        raise state
    data, tabs, dates, sources = state
    pattern, J, B, seed, t = task
    eligible, _, q, _ = tabs["SAA"]
    zones = v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = []
    for j, k in combinations(range(J), 2):
        idx = tabs["index"].get(tuple(sorted((zones[j], zones[k]))))
        if idx is not None:
            links.append((j, k, idx))
    j, k, ix = np.asarray(links, dtype=int).reshape(-1, 3).T
    ends = np.array([j, k])
    D, I = tabs["D"][:t+1, zones], tabs["I"][:t+1, ix]
    cache, rows = {}, []
    for scheme, n, d, interactions in training(t, D, I):
        edges = [(a, b, c) for (a, b), c in zip(ends.T, interactions)]
        plans = v2.solve(d, edges, B)
        plans["HALF"] = v2.solve(d, [(a, b, .5*c) for a, b, c in edges], B)["PAIR"]
        if scheme == "EXP":
            # NIGHT has no fitted model. Score its prediction under EXP.
            order = np.argsort(data.demand168.reshape(42, -1).sum(1), kind="stable")
            plans["NIGHT"] = np.random.default_rng(seed).permutation(order.repeat(B)[:J]), {}
        for model, (slots, stats) in plans.items():
            assert slots.shape == (J,) and ((0 <= slots) & (slots < 42)).all()
            assert np.bincount(slots).max() <= B
            pred = robust_saa.costs(d, interactions, ends, slots)
            if model == "PAIR":
                np.testing.assert_allclose(stats["objective"], pred, rtol=1e-6, atol=0)
            key = t, tuple(slots)
            if key not in cache:
                cache[key] = _cost(data, sources[t], reduction(zones, slots, q, 1))[0]
            rows.append(dict(zip(KEY, task), W=1, delta=0, test_week=dates[t], n_train=n,
                             policy=model if model == "NIGHT" else f"{model}_{scheme}",
                             scheme=scheme, model=model, oracle=cache[key],
                             surrogate=robust_saa.costs(D[t], I[t], ends, slots), pred=pred,
                             overlap=np.count_nonzero(slots[j] == slots[k]),
                             slots=" ".join(map(str, slots)),
                             solver="HiGHS" if v2.offline else "Gurobi", **stats))
    return task, pd.DataFrame(rows)


def complete(path):
    if not path.exists():
        return False
    with np.load(path) as a:
        return bool(a["complete"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    feb = all(map(complete, FEB))
    if not feb:
        if not args.test:
            parser.error("Run tables_feb.py first to complete all four February tables")
        print("Skipping t=22. Full February tables required for 20 and 80 jobs.", flush=True)
    folder = OUT / "test" if args.test else OUT
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "rolling_raw.csv"
    raw = read(path)
    batches = dict(tuple(raw.groupby(KEY))) if len(raw) else {}
    solver = "HiGHS" if args.offline else "Gurobi"
    done = {key for key, g in batches.items() if len(g) == len(POLICIES)
            and set(g.policy) == POLICIES and g.solver.eq(solver).all()}
    pending = [task for task in grid(args.test, feb) if task not in done]
    print("Pending", len(pending), flush=True)
    if not pending:
        return
    workers = min(len(pending), max(1, (mp.cpu_count()-2)//2))
    with mp.Pool(workers, init, (args.offline, feb)) as pool:
        for i, (task, batch) in enumerate(pool.imap_unordered(run, pending), 1):
            batches[task] = batch
            write(pd.concat(batches.values(), ignore_index=True), path)
            print(f"{i}/{len(pending)} {task} {solver}", flush=True)


if __name__ == "__main__":
    main()

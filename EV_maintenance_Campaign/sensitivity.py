"""Expanding-window behavioural sensitivity study.

--test retains all 12 weeks and the full response network, restricting closure
tables to tables_saa's five zones and scheduling three clustered jobs (B=1).
Test outputs go under tables_sens/test and results_saa/test.
"""
import argparse
from copy import copy
from functools import partial
import hashlib
from itertools import combinations
import json
import multiprocessing as mp
from unittest.mock import patch

import tables_saa as saa
import oracle_v2
import evaluate_v2
from common import ROOT, Data, np
from rolling import CELLS, INSTANCE
import robust_saa
from run_saa import OUT, TABLE, pd, read, reduction, v2, write

BASE = dict(distance_scale=3., outside_utility=-2.5, demand_scale=1.)
SETTINGS = {
    "base": BASE,
    "dist_lo": dict(BASE, distance_scale=1.5),
    "dist_hi": dict(BASE, distance_scale=6.),
    "load_hi": dict(BASE, demand_scale=1.15),
    "load_lo": dict(BASE, demand_scale=.85),
    "out_hi": dict(BASE, outside_utility=-1.5),
    "out_lo": dict(BASE, outside_utility=-3.5),
    # Extra load levels that locate the PCONST -> NOOVL switch point.
    "load_105": dict(BASE, demand_scale=1.05),
    "load_110": dict(BASE, demand_scale=1.10),
    "load_120": dict(BASE, demand_scale=1.20),
}
TEST_SETTINGS = ("base", "dist_hi")
POLICIES = ("SEP", "PAIR", "HALF", "NIGHT")
KEY = ["setting", *INSTANCE, "w"]
WEEKS = range(1, 5)
HIST = range(0, 19, 2)  # 10 alternate historical weeks; 8 recent weeks proved too few (base Feb w1 -36%)
ORIGINAL = oracle_v2.equilibrium.__defaults__
TABLE_INIT = saa.v2.init
SAVE = saa.save


def inject(setting):
    p = SETTINGS[setting]
    eq = oracle_v2.equilibrium
    eq.__defaults__ = (ORIGINAL[0], p["distance_scale"], p["outside_utility"], *ORIGINAL[3:])
    assert saa.v2.equilibrium is evaluate_v2.equilibrium is eq
    assert eq.__defaults__[1:3] == (p["distance_scale"], p["outside_utility"])


def check_defaults(setting):
    args = ([[3., 1.]], [[10., 10.]], [[0., 2.], [2., 0.]], [[0, 1], [0, 1]])
    p = SETTINGS[setting]
    implicit = evaluate_v2.equilibrium(*args)
    explicit = oracle_v2.equilibrium(*args, distance_scale=p["distance_scale"],
                                     outside_utility=p["outside_utility"])
    for field in explicit:
        np.testing.assert_array_equal(implicit[field], explicit[field])


def table_init(setting, data, baseline, q):
    inject(setting)
    TABLE_INIT(data, baseline, q)


class WeekFolder:
    """Redirect both partial and final saves made by tables_saa.build."""
    def __init__(self, path):
        self.path = path

    def __truediv__(self, name):
        return self.path


def signature(data, q, eligible, keys):
    digest = hashlib.sha256()
    for a in (data.demand168, data.margin168, data.capacity, data.distance, q, eligible, keys):
        digest.update(a.tobytes())
    return digest.hexdigest()


def weekly(setting, test, build, k, label, week, q, eligible, keys):
    source = TABLE / "test" if test else TABLE
    prefix = "feb" if label.startswith("feb_") else "scenario"
    original = source / f"{prefix}_{k}.npz"
    reuse = setting == "base" and (not test or original.exists())
    folder = ROOT / "tables_sens"
    folder = (folder / "test" if test else folder) / setting
    path = original if reuse else folder / f"week_{label}.npz"
    params = json.dumps(SETTINGS[setting], sort_keys=True)
    if path.exists():
        with np.load(path) as a:
            if not reuse and ("params" not in a or a["params"] != params):
                raise ValueError(f"Parameter mismatch in {path}")
            if a["week_start"] != label or a["signature"] != signature(week, q, eligible, keys):
                raise ValueError(f"Week or signature mismatch in {path}")
            for field, expected in (("Q_z", q), ("eligible", eligible), ("keys", keys)):
                np.testing.assert_array_equal(a[field], expected)
            if a["complete"]:
                d, interaction = a["d"], a["I"]
                assert np.isfinite(d[eligible]).all() and np.isfinite(interaction).all()
                print(setting, label, "verified", flush=True)
                return d, interaction
    if reuse or not build:
        raise RuntimeError(f"Missing or incomplete table {path}")
    folder.mkdir(parents=True, exist_ok=True)
    # The partial is pickled with the setting by Windows spawn. The parent
    # writes params on every checkpoint, including interrupted builds.
    initializer = partial(table_init, setting)
    with patch.object(saa.v2, "init", initializer), patch.object(saa, "save", partial(SAVE, params=params)):
        return saa.build(WeekFolder(path), k, week, q, eligible, keys,
                         max(1, mp.cpu_count()-2), label)


def prepare(setting, test, build):
    inject(setting)
    check_defaults(setting)
    data = Data()
    scale = SETTINGS[setting]["demand_scale"]
    data.sources = [(d * scale, m) for d, m in data.sources]
    data.demand168 = data.sources[0][0]
    root = saa.v2.OUT
    eligible = np.load(root / "eligible.npy")
    with np.load(root / "singletons.npz") as s, np.load(root / "pairs.npz") as p:
        q, keys = s["Q_z"], p["keys"]
        np.testing.assert_array_equal(q, p["Q_z"])
    if test:
        eligible = np.unique(keys[:4])[:5]
        assert len(eligible) == 5
        keys = keys[np.isin(keys, eligible).all(1)]
    with np.load(TABLE / "scenarios.npz") as s:
        np.testing.assert_array_equal(s["zones"], data.zones)
        dates, demand = s["week_starts"].tolist(), s["demand"]
        assert len(dates) == len(demand) == 19 and dates == sorted(set(dates))
    weeks = [(k, dates[k], demand[k]*scale, data.margin168) for k in HIST]
    weeks.extend((w, f"feb_w{w}", *data.sources[w]) for w in WEEKS)
    tables = []
    for k, label, profile, margin in weeks:
        week = copy(data)
        week.demand168, week.margin168 = profile, margin
        tables.append(weekly(setting, test, build, k, label, week, q, eligible, keys))
    D, I = map(np.stack, zip(*tables))
    return data, eligible, q, dict(zip(map(tuple, keys), range(len(keys)))), D, I


def grid(setting, test):
    cells = [("clustered", 3, 1)] if test else CELLS
    return [(setting, *cell, seed, w) for cell in cells
            for seed in range(1 if test else 10) for w in WEEKS]


def diagnostics(data, setting, path):
    rows = []
    data._baseline_v2 = {}
    for w in WEEKS:
        demand, _ = data.sources[w]
        cap = np.broadcast_to(data.capacity, demand.shape)
        base = oracle_v2.equilibrium(demand, cap, data.distance, data.cand, tol=1e-11)
        assert base["converged"], (setting, w, base["max_cs"])
        data._baseline_v2[w] = base
        total, served = demand.sum(), base["assigned"].sum()
        rows.append(dict(setting=setting, **SETTINGS[setting], w=w, test_week=f"feb_w{w}",
                         total_demand=total, served_share=served/total,
                         outside_share=base["outside"].sum()/total,
                         mean_detour=base["detour"].sum()/served,
                         binding_share=(base["mu"] > 0).mean()))
    old = read(path)
    current = pd.DataFrame(rows)
    if len(old):
        current = pd.concat([old[old.setting != setting], current], ignore_index=True)
    write(current, path)


def init(setting, offline, inputs):
    global state
    inject(setting)
    v2.offline = offline
    state = inputs


def run(task):
    setting, pattern, J, B, seed, w = task
    data, eligible, q, index, D, I = state
    zones = v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = []
    for a, b in combinations(range(J), 2):
        ix = index.get(tuple(sorted((zones[a], zones[b]))))
        if ix is not None:
            links.append((a, b, ix))
    j, k, ix = np.asarray(links, dtype=int).reshape(-1, 3).T
    ends = np.array([j, k])
    n = len(HIST) + w - 1
    # Match rolling's EXP weighting and score every plan at full interaction.
    weights = np.ones(n) / n
    d = np.tensordot(weights, D[:n, zones], axes=1)
    interaction = np.tensordot(weights, I[:n, ix], axes=1)
    edges = list(zip(j, k, interaction))
    plans = v2.solve(d, edges, B)
    plans["HALF"] = v2.solve(d, [(a, b, .5*c) for a, b, c in edges], B)["PAIR"]
    order = np.argsort(data.demand168.reshape(42, -1).sum(1), kind="stable")
    plans["NIGHT"] = np.random.default_rng(seed).permutation(order.repeat(B)[:J]), {}
    cache, rows = {}, []
    for model, (slots, stats) in plans.items():
        assert slots.shape == (J,) and ((0 <= slots) & (slots < 42)).all()
        assert np.bincount(slots).max() <= B
        pred = robust_saa.costs(d, interaction, ends, slots)
        if model == "PAIR":
            np.testing.assert_allclose(stats["objective"], pred, rtol=1e-6, atol=1e-5)
        key = w, tuple(slots)
        if key not in cache:
            cache[key] = evaluate_v2._cost(data, w, reduction(zones, slots, q, 1))[0]
        rows.append(dict(setting=setting, **SETTINGS[setting], pattern=pattern, J=J, B=B,
                         seed=seed, w=w, test_week=f"feb_w{w}", n_train=n, policy=model,
                         oracle=cache[key], surrogate=robust_saa.costs(D[n, zones], I[n, ix], ends, slots),
                         pred=pred, overlap=np.count_nonzero(slots[j] == slots[k]),
                         slots=" ".join(map(str, slots)), solver="HiGHS" if v2.offline else "Gurobi",
                         W=1, delta=0, **stats))
    return task, pd.DataFrame(rows)


def evaluate(setting, test, offline, inputs):
    folder = OUT / "test" if test else OUT
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "sensitivity_raw.csv"
    baseline = folder / "sensitivity_baseline.csv"
    raw = read(path)
    batches = dict(tuple(raw.groupby(KEY, sort=False))) if len(raw) else {}
    solver = "HiGHS" if offline else "Gurobi"
    params = pd.Series(SETTINGS[setting])
    done = {key for key, g in batches.items() if key[0] == setting
            and len(g) == 4 and set(g.policy) == set(POLICIES) and g.solver.eq(solver).all()
            and g[params.index].eq(params).all().all()}
    pending = [task for task in grid(setting, test) if task not in done]
    print(setting, solver, "pending", len(pending), flush=True)
    if not pending and baseline.exists():
        old = read(baseline)
        old = old[old.setting == setting]
        if sorted(old.w) == list(WEEKS) and old[params.index].eq(params).all().all():
            return
    diagnostics(inputs[0], setting, baseline)
    if not pending:
        return
    workers = min(len(pending), max(1, (mp.cpu_count()-2)//2))
    with mp.Pool(workers, init, (setting, offline, inputs)) as pool:
        for i, (task, batch) in enumerate(pool.imap_unordered(run, pending), 1):
            batches[task] = batch
            write(pd.concat(batches.values(), ignore_index=True), path)
            print(f"{i}/{len(pending)} {task} {solver}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["all", "tables", "evaluate"])
    parser.add_argument("--setting", choices=SETTINGS)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    names = TEST_SETTINGS if args.test else SETTINGS
    if args.command != "all":
        if args.setting not in names:
            parser.error("Choose --setting from " + ", ".join(names))
        names = [args.setting]
    elif args.setting:
        parser.error("Use --setting with tables or evaluate")
    for setting in names:
        print(setting, SETTINGS[setting], flush=True)
        inputs = prepare(setting, args.test, args.command != "evaluate")
        if args.command != "tables":
            evaluate(setting, args.test, args.offline, inputs)


if __name__ == "__main__":
    main()

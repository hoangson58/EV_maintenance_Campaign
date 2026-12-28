"""Evaluate constant overlap penalties with cached MNL sensitivity tables."""
import argparse
from itertools import combinations

import numpy as np
import pandas as pd

import evaluate_v2
import robust_saa
import sensitivity as sens
from pconst_common import CONSTANT, PLUS, evaluate, schedules


def run(task):
    setting, pattern, J, B, seed, w = task
    data, eligible, q, index, D, I = sens.state
    zones = sens.v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = []
    for a, b in combinations(range(J), 2):
        ix = index.get(tuple(sorted((zones[a], zones[b]))))
        if ix is not None:
            links.append((a, b, ix))
    j, k, ix = np.asarray(links, dtype=int).reshape(-1, 3).T
    ends = np.array([j, k])
    n = len(sens.HIST) + w - 1
    weights = np.ones(n) / n
    d = np.tensordot(weights, D[:n, zones], axes=1)
    interaction = np.tensordot(weights, I[:n, ix], axes=1)
    cache, rows = {}, []
    for model, slots, stats, overlap, *_ in schedules(d, interaction, ends, B):
        key = w, tuple(slots)
        if key not in cache:
            cache[key] = evaluate_v2._cost(data, w, sens.reduction(zones, slots, q, 1))[0]
        rows.append(dict(setting=setting, **sens.SETTINGS[setting], pattern=pattern, J=J, B=B,
                         seed=seed, w=w, test_week=f"feb_w{w}", n_train=n, policy=model,
                         oracle=cache[key], surrogate=robust_saa.costs(D[n, zones], I[n, ix], ends, slots),
                         pred=robust_saa.costs(d, interaction, ends, slots), overlap=overlap,
                         slots=" ".join(map(str, slots)), solver="HiGHS" if sens.v2.offline else "Gurobi",
                         W=1, delta=0, **stats))
    return task, pd.DataFrame(rows)


def inputs_for(setting, test):
    # The small table cache predates HIST. Restrict the verified full tables
    # to the same five eligible zones as sensitivity.prepare(test=True).
    inputs = sens.prepare(setting, False, build=False)
    if not test:
        return inputs
    data, _, q, index, D, I = inputs
    with np.load(sens.saa.v2.OUT / "pairs.npz") as pairs:
        eligible = np.unique(pairs["keys"][:4])[:5]
    assert len(eligible) == 5
    subset = {key: i for key, i in index.items() if all(z in eligible for z in key)}
    return data, eligible, q, subset, D, I


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--setting", choices=sens.SETTINGS)
    args = parser.parse_args()
    folder = sens.OUT / "test" if args.test else sens.OUT
    names = sens.TEST_SETTINGS if args.test else sens.SETTINGS
    if args.setting:
        if args.setting not in names:
            parser.error("Test settings are " + ", ".join(names))
        names = [args.setting]
    for setting in names:
        inputs = inputs_for(setting, args.test)
        tasks = sens.grid(setting, args.test)
        initargs = (setting, args.offline, inputs)
        baseline = None
        if args.test:
            # Keep the historical eight-week test CSV intact.
            baseline = (folder / "sens_pconst_test_base.csv", sens.POLICIES, sens.run)
        evaluate(folder / ("sens_pconstp_raw.csv" if PLUS else "sens_pconst_raw.csv"), sens.KEY, tasks, CONSTANT,
                 run, sens.init, initargs, args.offline, sens.SETTINGS[setting], baseline)


if __name__ == "__main__":
    main()

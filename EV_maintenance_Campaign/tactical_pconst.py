"""Evaluate four additional tactical planners on the existing weekly SAA tables."""
import argparse
from itertools import combinations

import numpy as np
import pandas as pd

import run_saa as saa
from pconst_common import CONSTANT, evaluate, schedules
from tactical_v2 import grid

POLICIES = tuple(p + "_SAA" for p in ("HALF", *CONSTANT))


def run(instance):
    pattern, J, B, seed, W, delta = instance
    eligible, costs, q, pairs = saa.tabs["SAA"]
    zones = saa.v2.jobs(eligible, saa.data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links, values = [], []
    for j, k in combinations(range(J), 2):
        key = tuple(sorted((zones[j], zones[k])))
        if key in pairs:
            links.append((j, k))
            values.append(pairs[key])
    ends = np.asarray(links, dtype=int).reshape(-1, 2).T
    interaction = np.asarray(values).reshape(-1, 42)
    rows = []
    plans = schedules(costs[zones], interaction, ends, B, W, delta, half=True)
    for model, slots, stats, overlap, base, full, own, delay in plans:
        r = saa.reduction(zones, slots, q, W)
        out = saa.v2.week_cost(saa.data, r, density=False)
        rows.append(dict(policy=model+"_SAA", **stats, **out, delay=delay, crew_weeks=B*W,
                         saa_pred=full, sep_saa_pred=base, own_pred=own, overlap=overlap,
                         slots=" ".join(map(str, slots)),
                         zones=" ".join(map(str, saa.data.zones[zones]))))
    return instance, pd.DataFrame(rows).assign(**dict(zip(saa.KEY, instance)),
        rho_dens=J/(42*W*B), solver="HiGHS" if saa.v2.offline else "Gurobi")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    folder = saa.OUT / "test" if args.quick else saa.OUT
    evaluate(folder / "tactical_pconst_raw.csv", saa.KEY, grid(args.quick), POLICIES,
             run, saa.init, (saa.load(False, False), args.offline, False), args.offline)


if __name__ == "__main__":
    main()

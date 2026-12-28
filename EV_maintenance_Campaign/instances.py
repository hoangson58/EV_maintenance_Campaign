from itertools import product
import numpy as np


def grid(quick=False):
    for pattern, J, B, seed in product(("clustered", "dispersed"), (10,20,40,80,160),
                                       (2,4,8), range(4)):
        if J <= .75*42*B and (not quick or (pattern == "clustered" and
                                           J in (20,80) and B == 4 and seed == 0)):
            yield pattern, J, B, seed


def jobs(eligible, distance, pattern, J, seed):
    rng = np.random.default_rng(seed)
    if pattern == "clustered":
        center = rng.choice(eligible)
        dist = distance[center, eligible].copy()
        dist[eligible == center] = -1
        return eligible[np.argsort(dist, kind="stable")[:J]]
    return rng.choice(eligible, J, replace=False)

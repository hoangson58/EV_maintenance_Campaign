"""Crew-week prices are applied in analyze_v2 after scheduling."""
from itertools import product
from run_v2 import launch


def grid(quick=False):
    for seed, B, W, delta in product(range(20), (2,3,4,6,8), range(1,5), (0,100,300)):
        if 80 <= .75*42*W*B and (not quick or
                (seed == delta == 0 and B in (3,6) and W <= 2)):
            yield "clustered", 80, B, seed, W, delta


if __name__ == "__main__":
    launch("tactical", grid)

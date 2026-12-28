"""Build actual February week tables. --test uses the five-zone SAA subset."""
import argparse
from copy import copy
import multiprocessing as mp

import tables_saa as saa
from common import Data, np


class FebruaryFolder:
    """Redirect build's scenario filename, including intermediate checkpoints."""

    def __init__(self, folder):
        self.folder = folder

    def __truediv__(self, name):
        return self.folder / name.replace("scenario_", "feb_", 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    test = parser.parse_args().test
    folder = saa.OUT / "test" if test else saa.OUT
    folder.mkdir(parents=True, exist_ok=True)
    data = Data()
    base = saa.v2.OUT
    eligible = np.load(base / "eligible.npy")
    with np.load(base / "singletons.npz") as s, np.load(base / "pairs.npz") as p:
        q, keys = s["Q_z"], p["keys"]
        np.testing.assert_array_equal(q, p["Q_z"])
    if test:
        eligible = np.unique(keys[:4])[:5]
        assert len(eligible) == 5
        keys = keys[np.isin(keys, eligible).all(1)]
    workers = max(1, mp.cpu_count() - 2)
    for w in range(1, 5):
        week = copy(data)
        week.demand168, week.margin168 = data.sources[w]
        saa.build(FebruaryFolder(folder), w, week, q, eligible, keys, workers, f"feb_w{w}")


if __name__ == "__main__":
    main()

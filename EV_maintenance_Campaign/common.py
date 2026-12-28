import os
import sys
import time
from pathlib import Path
from contextlib import contextmanager
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent
TABLE = ROOT / "tables"
RESULT = ROOT / "results"
FIG = ROOT / "figures"
for directory in (TABLE, RESULT, FIG):
    directory.mkdir(exist_ok=True)
os.environ.update(OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
                  MPLCONFIGDIR=str(ROOT / ".mpl"), MPLBACKEND="Agg")
sys.path.insert(0, str(ROOT.parent / "Original"))
from run_maintenance_experiments import load_data, candidate_sets, simulate_response
import numpy as np


@contextmanager
def atomic(path):
    with NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as f:
        tmp = Path(f.name)
    try:
        yield tmp
        for i in range(61):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if i == 60:
                    raise
                time.sleep(1)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


class Data:
    def __init__(self):
        self.zones, times, actual, forecast, margin, self.capacity, self.distance, self.meta = load_data()
        self.cand = candidate_sets(self.distance)
        how = (times.dt.dayofweek * 24 + times.dt.hour).to_numpy()
        assert actual.shape == (672, 275) and (times.dt.month == 2).all()
        assert (np.diff(times.to_numpy()) == np.timedelta64(1, "h")).all()
        self.first = times.iloc[0]
        order = np.concatenate([i + how[i:i+168].argsort() for i in range(0, 672, 168)])
        assert np.array_equal(how[order], np.tile(np.arange(168), 4))
        def weeks(a):
            return a[order].reshape(4, 168, 275)
        self.demand168 = weeks(forecast).mean(0)
        self.margin168 = weeks(margin).mean(0)
        self.sources = [(self.demand168, self.margin168), *zip(weeks(actual), weeks(margin))]
        self.base = {}

    def simulate(self, w, closed):
        return simulate_response(self.sources[w][0], closed, self.capacity, self.distance, self.cand)

    def components(self, closed, w=0):
        if w not in self.base:
            self.base[w] = self.simulate(w, np.zeros_like(closed))
        b, s = self.base[w], self.simulate(w, closed)
        return np.column_stack((((b["served"] - s["served"]) * self.sources[w][1]).sum(1),
                                s["outside"] - b["outside"],
                                (s["overload"] - b["overload"]).sum(1),
                                s["detour"] - b["detour"]))

    def hourly(self, closed, w=0):
        return self.components(closed, w) @ WEIGHTS


WEIGHTS = np.array([1., 2., 1., .03])

"""Build independent weekly cost tables, then average their coefficients."""
import argparse
import hashlib
import multiprocessing as mp
from time import perf_counter
import tables_v2 as v2  # sets single-thread environment before importing numpy
from common import Data, atomic, np
from scenarios import OUT


def save(path, **fields):
    with atomic(path) as tmp:
        np.savez(tmp, **fields)


def timed(task):
    start = perf_counter()
    i, slots, _, ok, *info = v2.compute(task)
    if not ok or not np.isfinite(slots).all():
        raise RuntimeError((task, ok, info))
    return i, slots, perf_counter() - start


def build(folder, k, data, q, eligible, keys, workers, date):
    start = perf_counter()
    path = folder / f"scenario_{k}.npz"
    digest = hashlib.sha256()
    for x in (data.demand168, data.margin168, data.capacity, data.distance, q, eligible, keys):
        digest.update(x.tobytes())
    signature = digest.hexdigest()
    n = len(eligible)
    raw = np.full((n + len(keys), 42), np.nan)
    seconds = np.zeros(len(raw))
    if path.exists():
        with np.load(path) as old:
            if old["signature"] == signature and old["week_start"] == date:
                if old["complete"]:
                    print(k, date, "already complete")
                    return old["d"], old["I"]
                raw, seconds = old["raw"], old["seconds"]
    cap = np.broadcast_to(data.capacity, data.demand168.shape)
    base = v2.equilibrium(data.demand168, cap, data.distance, data.cand, tol=1e-11)
    assert base["converged"], (date, base["max_cs"])
    baseline_time = perf_counter() - start
    meta = dict(signature=signature, week_start=date, seconds=seconds,
                keys=keys, eligible=eligible, Q_z=q)
    tasks = [(i, eligible[i:i+1] if i < n else keys[i-n], slice(None))
             for i in np.flatnonzero(np.isnan(raw[:, 0]))]
    # One pool per scenario so each worker receives the baseline only once.
    if tasks:
        with mp.Pool(min(workers, len(tasks)), v2.init, (data, base, q)) as pool:
            for count, (i, slots, elapsed) in enumerate(pool.imap_unordered(timed, tasks), 1):
                raw[i], seconds[i] = slots, elapsed
                if count % 200 == 0:
                    save(path, **meta, complete=False, raw=raw)
                    print(date, count, "/", len(tasks), flush=True)
    assert np.isfinite(raw).all()
    d = np.full((len(data.zones), 42), np.nan)
    d[eligible] = raw[:n]
    interaction = raw[n:] - d[keys[:, 0]] - d[keys[:, 1]]
    assert np.isfinite(interaction).all()
    save(path, **meta, complete=True, d=d, I=interaction)
    print(f"{k} {date} wall={perf_counter()-start:.2f}s baseline={baseline_time:.3f}s "
          f"calls={len(raw)} mean={seconds.mean():.5f}s/call", flush=True)
    return d, interaction


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    test = parser.parse_args().test
    folder = OUT / "test" if test else OUT
    folder.mkdir(exist_ok=True)
    data = Data()
    eligible = np.load(v2.OUT / "eligible.npy")
    with np.load(v2.OUT / "singletons.npz") as s, np.load(v2.OUT / "pairs.npz") as p:
        q, keys = s["Q_z"], p["keys"]
    with np.load(OUT / "scenarios.npz") as s:
        np.testing.assert_array_equal(s["zones"], data.zones)
        demand, dates = s["demand"], s["week_starts"]
    workers = max(1, mp.cpu_count()-2)
    print(len(dates), len(eligible), len(keys), "workers", workers, flush=True)
    if test:
        # Include an interacting neighborhood even if the first five IDs are far apart.
        eligible = np.unique(keys[:4])[:5]
        assert len(eligible) == 5
        keys = keys[np.isin(keys, eligible).all(1)]
        demand, dates = demand[:1], dates[:1]
    ds, interactions = [], []
    for k, (profile, date) in enumerate(zip(demand, dates)):
        data.demand168 = profile
        d, interaction = build(folder, k, data, q, eligible, keys, workers, date)
        ds.append(d[eligible])
        interactions.append(interaction)
    mean, std = np.full_like(d, np.nan), np.full_like(d, np.nan)
    mean[eligible], std[eligible] = np.mean(ds, 0), np.std(ds, 0)
    save(folder / "saa_mean.npz", d=mean, d_std=std, I=np.mean(interactions, 0),
         I_std=np.std(interactions, 0), keys=keys, Q_z=q, eligible=eligible,
         S=len(dates), week_starts=dates)


if __name__ == "__main__":
    main()

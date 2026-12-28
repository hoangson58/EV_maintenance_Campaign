import multiprocessing as mp
import os
import time
from itertools import combinations

os.environ.update(OMP_NUM_THREADS="1", BLIS_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
from common import ROOT, Data, atomic, np
from oracle_v2 import equilibrium, cost_components, partial
import pandas as pd

OUT = ROOT / "tables_v2"
TOL = 1e-8


def init(data, baseline, reduction):
    global A, BASE, QZ
    A, BASE, QZ = data, baseline, reduction


def compute(task):
    i, zones, hours = task
    c = np.broadcast_to(A.capacity, A.demand168.shape).copy()
    c[hours, zones] -= QZ[zones]
    state = equilibrium(A.demand168, c, A.distance, A.cand, mu0=BASE["mu"], tol=TOL)
    parts, weights = cost_components(BASE, state, A.margin168)
    loss = BASE["W"] - state["W"]
    return (i, (parts @ weights).reshape(42, 4).sum(1), parts.sum(0),
            state['converged'], state['iterations'], state['max_violation'],
            state['max_cs'], loss.min(), np.count_nonzero(loss < -1e-6))


def build(pool, name, keys, Q, q, phi, d=None):
    start = time.perf_counter()
    keys = np.asarray(keys, int)
    field = "d" if d is None else "I"
    values = np.full((len(keys), 42), np.nan)
    parts = np.full((len(keys), 4), np.nan)
    diagnostics = np.full((len(keys), 6), np.nan)
    print(name, len(keys), flush=True)
    tasks = ((i, key, slice(None)) for i, key in enumerate(keys))
    for n, (i, slots, totals, *info) in enumerate(pool.imap_unordered(compute, tasks), 1):
        values[i] = slots if d is None else slots - d[keys[i, 0]] - d[keys[i, 1]]
        parts[i] = totals
        diagnostics[i] = info
        if not info[0]:
            print("NONCONVERGED", keys[i], info, flush=True)
        if n % 100 == 0 or n == len(keys):
            print(name, n, round(time.perf_counter()-start, 2), "s", flush=True)
    ok, it, v, cs, loss, count = diagnostics.T
    print(f"{name} nonconverged={(ok==0).sum()} max_iter={it.max():g} "
          f"max_violation={v.max():.5g} max_cs={cs.max():.5g} "
          f"min_W_loss={loss.min():.9g} increases_gt_1e-6={count.sum():g}/{len(keys)*168}", flush=True)
    assert np.isfinite(values).all() and np.isfinite(diagnostics).all()
    with atomic(OUT / (name+".npz")) as tmp:
        np.savez(tmp, keys=keys, components=parts, Q=Q, Q_z=q, phi=phi,
                 converged=ok.astype(bool), iterations=it.astype(int), max_violation=v,
                 max_cs=cs, min_welfare_loss=loss, welfare_increases=count, **{field: values})
    return values


def report(label, d, zones):
    weekly = d.sum(1)
    print(label, "d < -1", (d < -1).sum(), "/", d.size, "negative weekly", (weekly < 0).sum())
    print("lowest (zone, zero-based slot, RMB)", [
        (str(zones[z]), int(t), round(float(d[z,t]), 6))
        for z,t in zip(*np.unravel_index(np.argsort(d.ravel())[:5], d.shape))])
    print("weekly 0/5/25/50/75/95/100%", np.round(np.percentile(weekly,[0,5,25,50,75,95,100]), 5), flush=True)


def main():
    start = time.perf_counter()
    OUT.mkdir(exist_ok=True)
    (ROOT / "results_v2").mkdir(exist_ok=True)
    a = Data()
    eligible, Q, q, phi = partial(a)
    cap = np.broadcast_to(a.capacity, a.demand168.shape)
    base = equilibrium(a.demand168, cap, a.distance, a.cand, tol=1e-11)
    workers = max(1, mp.cpu_count()-2)
    print("workers", workers, "eligible", len(eligible), "Q", Q, "baseline converged",
          base["converged"], "iterations", base["iterations"], flush=True)
    assert base["converged"]
    init(a, base, q)
    with mp.Pool(workers, init, (a, base, q)) as pool:
        d = build(pool, "singletons", [(i,) for i in range(len(a.zones))], Q, q, phi)
        for z,t in [(0,0), (137,20), (274,41)]:
            _, slots, _, ok, *_ = compute((0, np.array([z]), slice(4*t, 4*t+4)))
            assert ok, ("nonconverged slot", z, t)
            np.testing.assert_allclose(slots, np.eye(42)[t]*d[z,t], atol=1e-8)
        print("PASS 3 slot checks")
        report("v2", d, np.asarray(a.zones))
        with atomic(OUT / "eligible.npy") as tmp:
            np.save(tmp, eligible)
        with atomic(OUT / "partial.csv") as tmp:
            pd.DataFrame(dict(zone=a.zones, cap=a.capacity, Q=Q, Q_z=q, phi=phi,
                              mean_demand=a.demand168.mean(0), weekly_cost=d.sum(1))).to_csv(tmp,index=False)
        sets = list(map(set, a.cand))
        keys = [(i,j) for i,j in combinations(eligible,2)
                if i in sets[j] or j in sets[i] or sets[i] & sets[j]]
        I = build(pool, "pairs", keys, Q, q, phi, d)
        print("I<0", (I<0).sum(), "/", I.size, (I<0).mean(), "I<-0.01", (I<-.01).mean())
    print("tables total", time.perf_counter()-start, "s")


if __name__ == "__main__":
    main()

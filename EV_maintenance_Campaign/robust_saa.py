"""Shrinkage, training-week CV, tail risk and sample size on the density grid."""
import argparse
import multiprocessing as mp
from itertools import combinations
from time import perf_counter

import run_saa as saa
from run_saa import KEY, OUT, TABLE, np, pd, read, reduction, v2, write
from scipy.sparse import coo_matrix

S = 19
ALPHA, LAMBDA = .8, .5
KAPPAS = (0, .25, .5, .75, 1.)
SIZES = (1, 3, 6, 12)
POLICIES = tuple(f"K{k:g}" for k in KAPPAS) + ("CV", "CVAR") + tuple(
    f"{model}_S{n}" for n in SIZES for model in ("SEP", "PAIR"))


def load():
    tables = saa.load(False, True)
    eligible, d, q, pairs = tables["SAA"]
    with np.load(TABLE / "saa_mean.npz") as mean:
        assert mean["S"] == S
        keys, dates = mean["keys"], mean["week_starts"]
    D, I = [], []
    for s in range(S):
        with np.load(TABLE / f"scenario_{s}.npz") as a:
            assert a["complete"] and a["week_start"] == dates[s]
            for name, expected in (("keys", keys), ("eligible", eligible), ("Q_z", q)):
                np.testing.assert_array_equal(a[name], expected)
            D.append(a["d"])
            I.append(a["I"])
    D, I = np.stack(D), np.stack(I)
    assert np.isfinite(D[:, eligible]).all() and np.isfinite(I).all()
    np.testing.assert_allclose(D[:, eligible].mean(0), d[eligible], atol=1e-10)
    np.testing.assert_allclose(I.mean(0), list(pairs.values()), atol=1e-10)
    return {"SAA": tables["SAA"], "D": D, "I": I, "index": dict(zip(pairs, range(len(keys))))}


def costs(D, I, ends, slots):
    """Full interaction costs for one or multiple scenarios."""
    j, k = ends
    e = np.flatnonzero(slots[j] == slots[k])
    return (D[..., np.arange(len(slots)), slots].sum(-1)
            + I[..., e, slots[j[e]]].sum(-1))


def tail(c):
    # An empirical quantile minimizes the RU expression, including fractional tails.
    eta = np.sort(c)[int(ALPHA * len(c))]
    return eta + np.maximum(c - eta, 0).mean() / (1 - ALPHA)


def risk(c):
    return (1 - LAMBDA) * c.mean() + LAMBDA * tail(c)


def cvar_model(D, I, ends, B, start):
    """Shared sparse MILP with columns x, exact products y, eta, excesses u."""
    s, J, T = D.shape
    nx = J*T
    edge, t = np.nonzero(np.any(I != 0, axis=0))
    j, k = ends[:, edge]
    a, b = j*T + t, k*T + t
    y = nx + np.arange(len(t))
    eta = nx + len(t)
    n = eta + 1 + s
    C = np.column_stack((D.reshape(s, nx), I[:, edge, t]))
    obj = np.r_[(1-LAMBDA)*C.mean(0), LAMBDA, np.full(s, LAMBDA/((1-ALPHA)*s))]
    lb = np.zeros(n)
    lb[eta] = -np.inf
    ub = np.full(n, np.inf)
    ub[:eta] = 1
    # First J rows are equalities. Every remaining row is an upper bound.
    x = np.arange(nx)
    r = J + T + 3*np.arange(len(t))
    h = J + T + 3*len(t) + np.arange(s)
    scenario, col = np.nonzero(C)
    rows = np.concatenate([x//T, J+x%T, r,r,r, r+1,r+1, r+2,r+2, h[scenario],h,h])
    cols = np.concatenate([x,x, a,b,y, y,a, y,b, col,np.full(s,eta),eta+1+np.arange(s)])
    one = np.ones(len(t))
    vals = np.concatenate([np.ones(2*nx), one,one,-one, one,-one, one,-one,
                           C[scenario,col], -np.ones(2*s)])
    rhs = np.r_[np.ones(J), np.full(T,B), np.tile([1.,0.,0.],len(t)), np.zeros(s)]
    A = coo_matrix((vals,(rows,cols)), shape=(len(rhs),n)).tocsr()
    warm = np.zeros(n)
    warm[np.arange(J)*T + start] = 1
    warm[y] = warm[a]*warm[b]
    c = C @ warm[:eta]
    warm[eta] = np.sort(c)[int(ALPHA*s)]
    warm[eta+1:] = np.maximum(c-warm[eta], 0)
    return obj, lb, ub, A, rhs, warm


def gurobi(J, nx, obj, lb, ub, A, rhs, warm):
    import gurobipy as gp
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag", 0)
        env.start()
        with gp.Model(env=env) as m:
            m.Params.Threads, m.Params.TimeLimit, m.Params.MIPGap = 2, 120, 1e-4
            types = np.where(np.arange(len(obj)) < nx, "B", "C")
            z = m.addMVar(len(obj), lb=lb, ub=ub, obj=obj, vtype=types)
            z.Start = warm
            m.addMConstr(A[:J], z, "=", rhs[:J])
            m.addMConstr(A[J:], z, "<", rhs[J:])
            m.optimize()
            if not m.SolCount or m.Status not in (gp.GRB.OPTIMAL, gp.GRB.TIME_LIMIT):
                raise RuntimeError(f"Gurobi status {m.Status}")
            return z.X, m.ObjVal, m.MIPGap, m.Runtime


def highs(J, nx, obj, lb, ub, A, rhs, warm):
    lower = np.full(len(rhs), -np.inf)
    lower[:J] = 1
    options = dict(threads=2, time_limit=120., mip_rel_gap=1e-4)
    try:
        import highspy
    except ImportError:
        # Same SciPy interface as offline.py. It cannot accept a MIP start.
        from scipy.optimize import Bounds, LinearConstraint, milp
        tic = perf_counter()
        result = milp(obj, integrality=(np.arange(len(obj)) < nx).astype(int),
                      bounds=Bounds(lb,ub), constraints=LinearConstraint(A,lower,rhs),
                      options=options)
        if result.x is None or result.status not in (0,1):
            raise RuntimeError(result.message)
        return result.x, result.fun, result.mip_gap, perf_counter()-tic

    m = highspy.Highs()
    m.setOptionValue("output_flag", False)
    for name, value in options.items():
        m.setOptionValue(name, value)
    m.addVars(len(obj), lb, ub)
    indices = np.arange(len(obj), dtype=np.int32)
    m.changeColsCost(len(obj), indices, obj)
    m.changeColsIntegrality(nx, indices[:nx], np.ones(nx, dtype=np.uint8))
    m.addRows(len(rhs), lower, rhs, A.nnz, A.indptr, A.indices, A.data)
    initial = highspy.HighsSolution()
    initial.col_value = warm.tolist()
    initial.value_valid = True
    m.setSolution(initial)
    m.run()
    sol = m.getSolution()
    if not sol.value_valid or m.getModelStatus() not in (
            highspy.HighsModelStatus.kOptimal, highspy.HighsModelStatus.kTimeLimit):
        raise RuntimeError(f"HiGHS status {m.getModelStatus()}")
    return np.asarray(sol.col_value), m.getObjectiveValue(), m.getInfo().mip_gap, m.getRunTime()


def cvar(D, I, ends, B, start):
    _, J, T = D.shape
    solve = highs if v2.offline else gurobi
    z, obj, gap, elapsed = solve(J, J*T, *cvar_model(D, I, ends, B, start))
    slots = z[:J*T].reshape(J,T).argmax(1)
    value = risk(costs(D,I,ends,slots))
    assert value <= obj + 1e-6*max(1, abs(obj)), (value, obj)  # eta may be suboptimal at time limit
    if gap < 1e-6:
        np.testing.assert_allclose(value, obj, rtol=1e-6, atol=1e-5)
    benchmark = risk(costs(D,I,ends,start))
    assert obj <= benchmark + 1e-6, (obj, benchmark)
    return slots, dict(cvar_obj=obj, cvar_gap=gap, cvar_runtime=elapsed)


def plans(D, I, ends, d, interactions, B, seed):
    def solve(linear, coeff):
        return v2.solve(linear, [(j,k,v) for (j,k),v in zip(ends.T,coeff)], B)

    def shrink(linear, coeff):
        for weight in KAPPAS[1:]:
            result = solve(linear, weight*coeff)
            if weight == KAPPAS[1]:
                yield result["SEP"]
            yield result["PAIR"]

    schedules = {}
    for weight, (slots, stats) in zip(KAPPAS, shrink(d,interactions)):
        schedules[f"K{weight:g}"] = slots
        if weight == 1:
            np.testing.assert_allclose(costs(d,interactions,ends,slots), stats["objective"],
                                       rtol=1e-6, atol=1e-5)
    scores = np.empty((S,len(KAPPAS)))
    for s in range(S):
        fold = shrink((S*d-D[s])/(S-1), (S*interactions-I[s])/(S-1))
        for i, (slots, _) in enumerate(fold):
            scores[s,i] = costs(D[s],I[s],ends,slots)
    avg = scores.mean(0)
    best = KAPPAS[avg.argmin()]
    schedules["CV"] = schedules[f"K{best:g}"]
    schedules["CVAR"], info = cvar(D,I,ends,B,schedules["K1"])
    for n in SIZES:
        subset = np.random.default_rng([seed,n,7]).choice(S,n,replace=False)
        for name, (slots, _) in solve(D[subset].mean(0), I[subset].mean(0)).items():
            schedules[f"{name}_S{n}"] = slots
    info.update(cv_kappa=best, **{f"cv_score_{k:g}":v for k,v in zip(KAPPAS,avg)})
    return schedules, info


def run(instance):
    pattern, J, B, seed, W, delta = instance
    assert W == 1 and delta == 0
    tabs, data = saa.tabs, saa.data
    eligible, mean, q, pairs = tabs["SAA"]
    zones = v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = {(j,k): tuple(sorted((zones[j],zones[k]))) for j,k in combinations(range(J),2)}
    links = {jk:key for jk,key in links.items() if key in pairs}
    ends = np.asarray(list(links), dtype=int).reshape(-1,2).T
    ix = [tabs["index"][key] for key in links.values()]
    D, I = tabs["D"][:,zones], tabs["I"][:,ix]
    d = mean[zones]
    interactions = np.asarray([pairs[key] for key in links.values()]).reshape(-1,42)
    schedules, info = plans(D,I,ends,d,interactions,B,seed)
    cache, rows = {}, []
    for policy in POLICIES:
        slots = schedules[policy]
        assert slots.shape == (J,) and ((0 <= slots) & (slots < 42)).all()
        assert np.bincount(slots).max() <= B
        key = tuple(slots)
        if key not in cache:
            feb = v2.week_cost(data, reduction(zones,slots,q,1), density=True)
            c = costs(D,I,ends,slots)
            predicted = costs(d,interactions,ends,slots)
            np.testing.assert_allclose(c.mean(), predicted, atol=1e-7)
            cache[key] = dict(**feb, surrogate_mean=predicted, surrogate_cvar=tail(c),
                              slots=" ".join(map(str,slots)),
                              overlap=np.count_nonzero(slots[ends[0]] == slots[ends[1]]))
        rows.append(dict(zip(KEY,instance), policy=policy, **cache[key], **info,
                         solver="HiGHS" if v2.offline else "Gurobi"))
    return pd.DataFrame(rows)


def launch():
    parser = argparse.ArgumentParser()
    for flag in ("offline","quick","test"):
        parser.add_argument("--"+flag, action="store_true")
    args = parser.parse_args()
    folder = OUT / "test" if args.test else OUT
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "robust_raw.csv"
    raw = read(path)
    done = set()
    if len(raw):
        for key, g in raw.groupby(KEY):
            if (len(g)==len(POLICIES) and set(g.policy)==set(POLICIES)
                    and g.solver.nunique()==1 and (args.offline or g.solver.eq("Gurobi").all())):
                done.add(key)
    pending = [i for i in v2.grid(args.quick) if i not in done]
    print("Pending",len(pending),flush=True)
    if pending:
        workers = min(len(pending), max(1,(mp.cpu_count()-2)//2))
        with mp.Pool(workers, saa.init, (load(),args.offline,True)) as pool:
            for batch in pool.imap_unordered(run,pending):
                raw = pd.concat([raw,batch],ignore_index=True).drop_duplicates(KEY+["policy"],keep="last")
                write(raw,path)
                r = batch.iloc[0]
                print(f"{r.pattern} J={r.J} B={r.B} seed={r.seed} CV={r.cv_kappa:g} "
                      f"CVAR={r.cvar_obj:.4f} schedules={batch.slots.nunique()}", flush=True)
    return raw


if __name__ == "__main__":
    launch()

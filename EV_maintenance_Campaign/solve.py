from itertools import combinations
from time import perf_counter
from common import TABLE, np
import gurobipy as gp
from gurobipy import GRB

POLICIES = ("SEP", "PAIR", "RANDOM-FEASIBLE", "NIGHT")


def tables():
    with np.load(TABLE / "singletons.npz") as f:
        d = f["d"]
    with np.load(TABLE / "pairs.npz") as f:
        values = f["I"]
        assert np.isfinite(values).all() and np.isfinite(d).all(), "Finish tables.py first"
        pairs = dict(zip(map(tuple, f["keys"]), values))
    return np.load(TABLE / "eligible.npy"), d, pairs


def optimize(env, d, edges, B, start=None):
    before = perf_counter()
    with gp.Model(env=env) as m:
        m.Params.Threads = 2
        m.Params.TimeLimit = 60
        m.Params.MIPGap = 1e-4
        J, T = d.shape
        x = m.addVars(J, T, vtype=GRB.BINARY, obj=dict(np.ndenumerate(d)))
        m.addConstrs(x.sum(j, "*") == 1 for j in range(J))
        m.addConstrs(x.sum("*", t) <= B for t in range(T))
        if start is not None:
            for (j,t), v in x.items():
                v.Start = int(start[j] == t)
            for j,k,c in edges:
                for t in np.flatnonzero(c):
                    y = m.addVar(lb=0, ub=1, obj=c[t])
                    y.Start = int(start[j] == start[k] == t)
                    if c[t] > 0:
                        m.addConstr(y >= x[j,t] + x[k,t] - 1)
                    else:
                        m.addConstr(y <= x[j,t])
                        m.addConstr(y <= x[k,t])
        m.optimize()
        if not m.SolCount or m.Status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
            raise RuntimeError(f"Gurobi status {m.Status}, solutions {m.SolCount}")
        slots = np.array([next(t for t in range(T) if x[j,t].X > .5) for j in range(J)])
        return slots, dict(objective=m.ObjVal, bound=m.ObjBound, gap=m.MIPGap,
                           runtime=m.Runtime, solve_wall=perf_counter()-before,
                           status=m.Status, nvars=m.NumVars, ncons=m.NumConstrs)


def evaluate(data, zones, d, edges, B, slots, policy, info):
    counts = np.bincount(slots, minlength=42)
    assert counts.max() <= B and len(counts) == 42 and len(slots) == len(set(zones))
    overlap = [c[slots[j]] for j,k,c in edges if slots[j] == slots[k]]
    sep = d[np.arange(len(slots)), slots].sum()
    pred = sep + sum(overlap)
    if info:
        np.testing.assert_allclose(info["objective"], sep if policy == "SEP" else pred,
                                   rtol=1e-6, atol=1e-5)
    closed = np.zeros((42,len(data.zones)), bool)
    closed[slots, zones] = True
    closed = closed.repeat(4, axis=0)
    costs = [data.hourly(closed,w).sum() for w in range(5)]
    return dict(policy=policy, **info, cost_in=costs[0], cost_out=np.mean(costs[1:]),
                **{f"week{i}": costs[i] for i in range(1,5)}, pair_pred=pred,
                trunc_error=pred-costs[0], overlap=len(overlap), max_jobs=counts.max(),
                slots=" ".join(map(str, slots)), zones=" ".join(map(str, data.zones[zones])))


def schedules(data, tabs, zones, B, seed, offline=False):
    _, single, pairs = tabs
    d = single[zones]
    J = len(zones)
    edges = []
    for j,k in combinations(range(J), 2):
        key = tuple(sorted((zones[j],zones[k])))
        if key in pairs:
            edges.append((j,k,pairs[key]))
    if offline:
        from offline import optimize as highs
        sep, stats = highs(None,d,edges,B)
        pair, stats2 = highs(None,d,edges,B,sep)
    else:
        with gp.Env(empty=True) as env:
            env.setParam("OutputFlag", 0)
            env.start()
            sep, stats = optimize(env,d,edges,B)
            pair, stats2 = optimize(env,d,edges,B,sep)
    random = np.random.default_rng(seed).choice(42*B,J,replace=False)//B
    order = np.argsort(data.demand168.reshape(42,-1).sum(1), kind="stable")
    night = np.random.default_rng(seed).permutation(order.repeat(B)[:J])
    return [evaluate(data,zones,d,edges,B,s,p,info)
            for p,(s,info) in zip(POLICIES, [(sep,stats),(pair,stats2),(random,{}),(night,{})])]

"""Explicit offline replication using SciPy's HiGHS interface."""
from time import perf_counter
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix


def optimize(env, d, edges, B, start=None):
    before = perf_counter()
    J,T = d.shape
    c = d.ravel().tolist()
    rows, cols, vals, lo, hi = [], [], [], [], []

    def add(terms, upper, lower=-np.inf):
        for i,v in terms:
            rows.append(len(lo))
            cols.append(i)
            vals.append(v)
        lo.append(lower)
        hi.append(upper)

    for j in range(J):
        add(((j*T+t,1) for t in range(T)),1,1)
    for t in range(T):
        add(((j*T+t,1) for j in range(J)),B)
    if start is not None:
        for j,k,coeff in edges:
            for t in np.flatnonzero(coeff):
                y = len(c)
                c.append(coeff[t])
                a,b = j*T+t,k*T+t
                if coeff[t]>0:
                    add([(a,1),(b,1),(y,-1)],1)
                else:
                    add([(y,1),(a,-1)],0)
                    add([(y,1),(b,-1)],0)
    A = coo_matrix((vals,(rows,cols)),shape=(len(lo),len(c))).tocsc()
    tic = perf_counter()
    res = milp(c,integrality=(np.arange(len(c))<J*T).astype(int),bounds=Bounds(0,1),
               constraints=LinearConstraint(A,lo,hi),
               options={"time_limit":60., "mip_rel_gap":1e-4,"threads":2})
    if res.x is None or res.status not in (0,1):
        raise RuntimeError(res.message)
    slots = res.x[:J*T].reshape(J,T).argmax(1)
    return slots, dict(objective=res.fun,bound=res.mip_dual_bound,gap=res.mip_gap,
                       runtime=perf_counter()-tic,solve_wall=perf_counter()-before,
                       status=res.status,nvars=len(c),ncons=len(lo))

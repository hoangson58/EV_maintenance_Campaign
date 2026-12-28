"""Capacity-constrained logit. Hours solve independently, including stopping."""
from itertools import zip_longest
import numpy as np


def partial(data):
    total = data.demand168.sum(axis=0)
    eligible = np.flatnonzero(total > np.percentile(total, 20))
    Q = float(np.median(data.capacity[eligible]))
    q = np.minimum(data.capacity, Q)
    phi = np.divide(q, data.capacity, out=np.zeros_like(q), where=data.capacity > 0)
    return eligible, Q, q, phi


def equilibrium(demand, cap, distance, cand, home_bonus=4.0, distance_scale=3.0,
                outside_utility=-2.5, eta=0.5, tol=1e-4, max_iter=3000, mu0=None):
    """Projected Nesterov descent with momentum .9 and upward step capped at 2."""
    demand, cap, distance = (np.asarray(x, float) for x in (demand, cap, distance))
    H, n = demand.shape
    if cap.shape != demand.shape or np.any(cap < 0) or len(cand) != n:
        raise ValueError("Check capacity and candidate dimensions and nonnegativity")
    O = np.array(list(zip_longest(*cand, fillvalue=-1)), dtype=int).reshape(-1, n).T.copy()
    valid = O >= 0
    O[~valid] = 0
    origin = np.arange(n)[:, None]
    dist = np.where(valid, distance[origin, O], 0.)
    u0 = -dist / distance_scale + home_bonus * (origin == O)
    available = cap > 1e-9
    mu = np.zeros_like(cap) if mu0 is None else np.maximum(0., np.asarray(mu0, float))
    mu[~available] = 0.
    last = mu.copy()
    scale = np.maximum(cap, 1.)
    assigned = np.empty_like(cap)
    outside, detour, W, violation, cs = np.empty((5, H))
    h = np.arange(H)
    # Subtract a fixed per-origin maximum before exponentiation. Prices
    # are nonnegative so all exponentials are bounded by one.
    shift = u0.max(axis=1, initial=outside_utility)
    dynamic = np.any(shift - outside_utility > 600)
    if not dynamic:
        weights = np.exp(u0 - shift[:, None]) * valid
        out = np.exp(outside_utility - shift)
    previous = -1
    for iteration in range(1, max_iter + 1):
        m = mu[h]
        if len(h) != previous:
            previous = len(h)
            idx = O + (np.arange(len(h)) * n)[:, None, None]
            avail = available[h]
            d = demand[h]
        if dynamic:
            u = np.where(valid & avail.ravel()[idx], u0 - m.ravel()[idx], -np.inf)
            shift = u.max(axis=2, initial=outside_utility)
            out = np.exp(outside_utility - shift)
            f = np.exp(u - shift[..., None])
        else:
            f = (np.exp(-m) * avail).ravel()[idx] * weights
        denom = out + f.sum(axis=2)
        factor = d / denom
        f *= factor[..., None]
        a = np.bincount(idx.ravel(), weights=f.ravel(), minlength=m.size).reshape(m.shape)
        r = (a - cap[h]) / scale[h]
        violation[h] = r.max(axis=1, initial=0.)
        cs[h] = np.abs(m * r).max(axis=1)
        done = (violation[h] < tol) & (cs[h] < tol)
        if iteration == max_iter:
            done[:] = True
        if done.any():
            j = h[done]
            assigned[j] = a[done]
            outside[j] = (factor * out)[done].sum(axis=1)
            detour[j] = np.einsum('hic,ic->h', f[done], dist)
            W[j] = (d * (shift + np.log(denom)))[done].sum(1) + (m[done] * cap[j]).sum(1)
            if done.all():
                break
        h = h[~done]
        step = np.maximum(0., m[~done] + np.minimum(eta * r[~done], 2.))
        mu[h] = np.maximum(0., step + .9 * (step - last[h]))
        last[h] = step
    return dict(assigned=assigned, outside=outside, detour=detour, mu=mu, wait=mu/2,
                W=W, welfare=W, converged=bool(max(violation.max(), cs.max()) < tol),
                iterations=iteration, max_violation=violation.max(), max_cs=cs.max())


def cost_components(base, state, margin):
    """Raw hourly differences in v1 column order, with congestion in column 3."""
    def congestion(s):
        return (s["wait"] * s["assigned"]).sum(axis=1)
    parts = np.column_stack((((base["assigned"] - state["assigned"]) * margin).sum(1),
                             state["outside"] - base["outside"],
                             congestion(state) - congestion(base),
                             state["detour"] - base["detour"]))
    return parts, np.array([1., 2., 1., .03])

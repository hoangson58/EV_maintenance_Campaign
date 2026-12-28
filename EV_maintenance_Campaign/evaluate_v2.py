"""Hourly partial closures. Components are raw differences in oracle order."""
from common import np
from oracle_v2 import equilibrium, cost_components

COMPONENTS = ("margin", "outside", "congestion", "detour")


def _cost(data, source, reduction):
    demand, margin = data.sources[source]
    cache = vars(data).setdefault("_baseline_v2", {})
    if source not in cache:
        base = equilibrium(demand, np.broadcast_to(data.capacity, demand.shape),
                           data.distance, data.cand, tol=1e-11)
        assert base["converged"], ("baseline", source, base["max_cs"])
        cache[source] = base
    base = cache[source]
    cap = data.capacity - reduction
    state = equilibrium(demand, cap, data.distance, data.cand,
                        mu0=base["mu"], tol=1e-8)
    assert state["converged"], (source, state["max_violation"], state["max_cs"])
    parts, weights = cost_components(base, state, margin)
    return np.r_[(parts @ weights).sum(), parts.sum(axis=0)]


def week_cost(data, slots_hours_reduction, *, density=False):
    """Sum W planning and matched February weeks. Density replays one week four times."""
    r = np.asarray(slots_hours_reduction, float)
    if r.ndim != 2 or r.shape[1] != len(data.capacity) or len(r) not in (168,336,504,672):
        raise ValueError("Expected one to four full weeks of hourly zone reductions")
    if not ((r >= 0) & (r <= data.capacity)).all():
        raise ValueError("Invalid capacity reduction")
    weeks = np.split(r, len(r)//168)
    if density and len(weeks) != 1:
        raise ValueError("Density requires W=1")
    plan = np.sum([_cost(data, 0, w) for w in weeks], axis=0)
    feb = np.array([_cost(data, i, w) for i, w in enumerate(weeks * (4 if density else 1), 1)])
    result = {f"week{i}": row[0] for i, row in enumerate(feb, 1)}
    for tag, values in (("in", plan), ("out", feb.mean(0) if density else feb.sum(0))):
        result.update({f"{name}_{tag}": v for name, v in zip(("cost", *COMPONENTS), values)})
    return result

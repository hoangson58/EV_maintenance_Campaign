"""Training-only saturation indicators and leave-one-setting-out switching rules."""
from itertools import combinations
from time import perf_counter

import sensitivity as sens
import oracle_v2
import numpy as np
import pandas as pd
from analyze_bias_variance import ratio
from analyze_sens_pconst import BASE, matched, report
from common import atomic
from rolling import CELLS, v2

ALTS = ("PAIR", "HALF", "NOOVL", "PCONSTP")
IND = ["glob_bind", "loc_bind", "timing_share", "neg_conflict", "beta_bt", "n_links"]
NAMES = list(sens.SETTINGS)
WEEK = ["setting", "w"]


def profiles(setting, data):
    with np.load(sens.TABLE / "scenarios.npz") as s:
        demand = s["demand"]
    weeks = [demand[k] * sens.SETTINGS[setting]["demand_scale"] for k in sens.HIST]
    return weeks + [data.sources[w][0] for w in sens.WEEKS]


def solve(data, demand):
    cap = np.broadcast_to(data.capacity, demand.shape)
    base = oracle_v2.equilibrium(demand, cap, data.distance, data.cand, tol=1e-9)
    assert base["converged"], (base["max_cs"], base["max_violation"])
    mu = base["mu"]
    if mu.shape != demand.shape:
        mu = mu.T
    assert mu.shape == demand.shape
    return mu > 0


def bindings(setting, data):
    path = sens.OUT / f"saturation_mu_{setting}.npz"
    weeks = profiles(setting, data)
    if path.exists():
        with np.load(path) as cache:
            binding = cache["binding"]
        assert binding.shape == (len(weeks), *weeks[0].shape) and binding.dtype == bool
        print(f"Using {path.name}", flush=True)
        return binding
    rows = []
    for i, demand in enumerate(weeks, 1):
        start = perf_counter()
        rows.append(solve(data, demand))
        print(f"{setting} equilibrium {i}/{len(weeks)} in {perf_counter()-start:.2f}s",
              flush=True)
    binding = np.stack(rows)
    with atomic(path) as tmp, tmp.open("wb") as f:
        np.savez_compressed(f, binding=binding)
    return binding


def metrics(train):
    ihat = train.mean(0)
    mean = ihat.mean(1, keepdims=True)
    pos = np.maximum(ihat, 0)
    pred, target = train[:-1].mean(0), train[-1]
    ah = pred - pred.mean(1, keepdims=True)
    at = target - target.mean(1, keepdims=True)
    return dict(timing_share=ratio(((ihat - mean)**2).sum(), (ihat**2).sum()),
                neg_conflict=ratio(pos[mean[:, 0] < 0].sum(), pos.sum()),
                beta_bt=ratio((ah * at).sum(), (ah**2).sum()), n_links=len(ihat))


def indicators(setting):
    print(f"Preparing {setting}", flush=True)
    data, eligible, q, index, D, I = sens.prepare(setting, False, build=False)
    binding = bindings(setting, data)
    assert I.shape == (len(binding), len(index), 42)
    # Count first so identical shares retain exact ties in rank correlations.
    counts = binding.sum(axis=1)
    for pattern, J, B in CELLS:
        for seed in range(10):
            zones = v2.jobs(eligible, data.distance, pattern, J, seed)
            assert len(set(zones)) == J
            pairs = (index.get(tuple(sorted(pair))) for pair in combinations(zones, 2))
            ix = [i for i in pairs if i is not None]
            for w in sens.WEEKS:
                n = len(sens.HIST) + w - 1
                hours = n * binding.shape[1]
                yield dict(setting=setting, pattern=pattern, J=J, B=B, seed=seed, w=w,
                           glob_bind=counts[:n].sum() / (hours * counts.shape[1]),
                           loc_bind=counts[:n, zones].sum() / (hours * J),
                           **metrics(I[:n, ix].astype(float, copy=False)))


def gaps(costs):
    return pd.DataFrame({f"gap_{x}": 100 * (costs.oracle_PCONST - costs["oracle_"+x])
                         / costs.oracle_SEP for x in ALTS})


def outcomes():
    tasks = [task for s in NAMES for task in sens.grid(s, False)]
    base = sens.OUT / "sensitivity_raw.csv"
    # Specify both policy sets explicitly, independent of PCONST_PLUS.
    raw, _ = matched(base, sens.OUT / "sens_pconst_raw.csv", BASE,
                     ("PCONST", "PCONSTH", "NOOVL"), sens.KEY, tasks)
    plus, _ = matched(base, sens.OUT / "sens_pconstp_raw.csv", ("SEP",),
                      ("PCONSTP",), sens.KEY, tasks)
    raw = pd.concat([raw, plus[plus.policy == "PCONSTP"]], ignore_index=True)
    for name, g in raw.groupby("setting"):
        params = sens.SETTINGS[name]
        assert g[list(params)].eq(pd.Series(params)).all().all(), name
        assert g.n_train.eq(len(sens.HIST)+g.w-1).all(), name
        assert g.test_week.eq("feb_w"+g.w.astype(str)).all(), name
    costs = raw.pivot(index=sens.KEY, columns="policy", values="oracle").add_prefix("oracle_")
    assert costs.shape == (280 * len(NAMES), 7) and np.isfinite(costs).all().all()
    assert (costs.oracle_SEP > 0).all()
    if "overlap" in raw:
        overlap = raw.pivot(index=sens.KEY, columns="policy", values="overlap")
        costs = costs.join(overlap.dropna(axis=1, how="all").add_prefix("overlap_"))
    return costs.join(gaps(costs)).reset_index()


def aggregate(raw, keys):
    groups = raw.groupby(keys, sort=False)
    costs = groups[[c for c in raw if c.startswith("oracle_")]].sum()
    overlap = ["overlap_"+p for p in ("PCONST", "NOOVL", "SEP") if "overlap_"+p in raw]
    return groups[IND + overlap].mean().join(costs).join(gaps(costs)).reset_index()


def correlations(raw, weekly):
    def rho(frame, k, gap):
        ranks = frame[[k, gap]].dropna().rank()
        return ranks[k].corr(ranks[gap]) if len(ranks) > 1 else np.nan

    rows = []
    for k in IND:
        for x in ALTS:
            gap = "gap_"+x
            within = pd.Series([rho(g, k, gap) for _, g in raw.groupby("setting")])
            rows.append(dict(indicator=k, X=x, pooled=rho(raw, k, gap),
                             mean_within=within.mean(), defined_settings=within.count(),
                             setting_week=rho(weekly, k, gap)))
    return pd.DataFrame(rows)


def thresholds(values, gain):
    """One row per setting. Gain is the change in setting saving per decision."""
    taus = []
    for i in range(len(values)):
        train = np.arange(len(values)) != i
        v = values[train].ravel()
        valid = v[np.isfinite(v)]
        q = np.quantile(valid, np.arange(1, 100)/100) if valid.size else []
        candidates = np.unique(np.r_[-np.inf, q, np.inf])[::-1]
        # The PCONST term is constant across candidates. Prefer larger tau on ties.
        switches = v > candidates[:, None]
        score = np.where(switches, gain[train].ravel(), 0.).sum(1) / train.sum()
        taus.append(candidates[score.argmax()])
    return np.asarray(taus)


def rules(raw, weekly):
    rows = []

    def add(level, k, x, saving, switched, taus=None):
        row = dict(level=level, indicator=k, X=x, mean_pct=saving.mean(),
                   min_pct=saving.min(), switch_frac=np.mean(switched))
        row.update(zip(NAMES, saving))
        if taus is not None:
            row.update(("tau_"+s, t) for s, t in zip(NAMES, taus))
        rows.append(row)

    for level, frame, size in [("instance-week", raw, 280), ("setting-week", weekly, 4)]:
        groups = frame.groupby("setting")
        assert groups.size().reindex(NAMES).eq(size).all()

        def matrix(column):
            return np.stack([groups.get_group(s)[column].to_numpy(float) for s in NAMES])

        sep = matrix("oracle_SEP").sum(1)
        pc = matrix("oracle_PCONST")
        base = 100 * (sep - pc.sum(1)) / sep
        if level == "instance-week":
            add("always", "-", "PCONST", base, 0.)
        values = {k: matrix(k) for k in IND}
        for x in ALTS:
            alt = matrix("oracle_"+x)
            gain = 100 * (pc - alt) / sep[:, None]
            if level == "instance-week":
                always = 100 * (sep - alt.sum(1)) / sep
                add("always", "-", x, always, 1.)
                best = 100 * (sep - np.minimum(pc, alt).sum(1)) / sep
                add("ex-post instance-week", "-", x, best, alt < pc)
                add("ex-post setting", "-", x, np.maximum(base, always), always > base)
            for k, v in values.items():
                taus = thresholds(v, gain)
                switch = v > taus[:, None]
                chosen = np.where(switch, alt, pc)
                add(level, k, x, 100 * (sep - chosen.sum(1)) / sep, switch, taus)
    return pd.DataFrame(rows)


def summarize(raw, out):
    weekly = aggregate(raw, WEEK)
    assert len(weekly) == 4 * len(NAMES)
    settings = aggregate(raw, ["setting"]).drop(columns=["beta_bt", "n_links"])
    settings = settings.loc[:, ~settings.columns.str.startswith("oracle_")]
    table = rules(raw, weekly)
    sens.write(table, out / "saturation_summary.csv")
    notes = [
        "Positive gaps favor X over PCONST. Gaps and savings are percentages of SEP cost. "
        "Grouped gaps use summed costs. Spearman correlations omit missing pairs and "
        "the within-setting mean excludes undefined correlations.",
        "Each fold fits the threshold on six settings, maximizing their equally weighted "
        "mean saving over SEP. Candidates are percentiles 1 through 99 and both infinities. "
        "Ties favor the largest threshold. Switch to X only above the threshold. "
        "Missing values default to PCONST. Weekly decisions use the mean of available values.",
        "Each setting column gives held-out saving (%) for the rules. Each tau column "
        "identifies the threshold used for that setting. switch_frac counts switched "
        "instance-weeks. Ex-post bounds choose between PCONST and X using realized costs."
    ]
    tau = ["tau_"+s for s in NAMES]
    report(out / "saturation_summary.md", "Saturation and policy switching", notes, [
        ("Spearman correlations", correlations(raw, weekly)),
        ("Savings and switch fractions", table.drop(columns=tau)),
        ("Held-out thresholds", table.loc[table.indicator != "-", ["level", "indicator", "X", *tau]]),
        ("Setting means and pooled gaps", settings)])


def main():
    costs = outcomes()
    features = pd.DataFrame(row for s in NAMES for row in indicators(s))
    raw = features.merge(costs, on=sens.KEY, validate="one_to_one")
    assert len(raw) == 280 * len(NAMES)
    sens.write(raw, sens.OUT / "saturation_raw.csv")
    print(f"Evaluating rules on {len(raw)} instance-weeks", flush=True)
    summarize(raw, sens.OUT)
    print(f"Wrote saturation_raw.csv and saturation_summary.csv/.md in {sens.OUT}", flush=True)


if __name__ == "__main__":
    main()

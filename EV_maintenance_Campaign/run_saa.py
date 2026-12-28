"""Compare plans on matched instances. Truncation can be added after solving."""
import argparse
import multiprocessing as mp
from itertools import combinations
from common import ROOT, Data, atomic, np
import pandas as pd
import run_v2 as v2
from evaluate_v2 import _cost
from scenarios import OUT as TABLE

OUT = ROOT / "results_saa"
KEY = v2.KEY
SAA = {"SEP_SAA", "PAIR_SAA"}


def write(df, path):
    with atomic(path) as tmp:
        df.to_csv(tmp, index=False)


def read(path):
    return pd.read_csv(path, float_precision="round_trip") if path.exists() else pd.DataFrame()


def load(test, density):
    folder = TABLE / "test" if test else TABLE
    with np.load(folder / "saa_mean.npz") as t:
        zones, q, d, keys, values = (t[k] for k in ("eligible","Q_z","d","keys","I"))
        dates = t["week_starts"]
        assert len(dates) == t["S"]
        assert np.isfinite(d[zones]).all() and np.isfinite(values).all()
    with np.load(TABLE / "scenarios.npz") as s:
        np.testing.assert_array_equal(dates, s["week_starts"][:1] if test else s["week_starts"])
    tabs = {"SAA": (zones, d, q, dict(zip(map(tuple, keys), values)))}
    if density:
        eligible, mean, reduction, pairs = v2.tables()
        np.testing.assert_array_equal(q, reduction)
        if not test:
            np.testing.assert_array_equal(zones, eligible)
        assert set(tabs["SAA"][3]) == {k for k in pairs if k[0] in zones and k[1] in zones}
        tabs["MEAN"] = zones, mean, q, pairs
    return tabs


def init(tables, offline, density):
    global data, tabs, replay
    data, tabs, replay = Data(), tables, density
    v2.offline = offline


def reduction(zones, slots, q, W):
    r = np.zeros((42*W, len(q)))
    r[slots, zones] = q[zones]
    return r.repeat(4, axis=0)


def run(instance):
    pattern, J, B, seed, W, delta = instance
    eligible, d, q, pairs = tabs["SAA"]
    zones = v2.jobs(eligible, data.distance, pattern, J, seed)
    assert len(set(zones)) == J
    links = {(j,k): tuple(sorted((zones[j], zones[k]))) for j,k in combinations(range(J), 2)}
    links = {jk:key for jk,key in links.items() if key in pairs}
    schedules = {}
    for label, (_, costs, _, interactions) in tabs.items():
        linear = np.tile(costs[zones], (1,W)) + delta*(np.arange(42*W)/42)
        edges = [(j,k,np.tile(interactions[key], W)) for (j,k),key in links.items()]
        for policy, result in v2.solve(linear, edges, B).items():
            schedules[policy+"_"+label] = result
    if replay:
        order = np.argsort(data.demand168.reshape(42,-1).sum(1), kind="stable")
        schedules["NIGHT"] = np.random.default_rng(seed).permutation(order.repeat(B)[:J]), {}
    rows = []
    for policy, (slots, stats) in schedules.items():
        assert slots.shape == (J,) and ((0 <= slots) & (slots < 42*W)).all()
        assert np.bincount(slots).max() <= B
        overlap = [(key, slots[j]%42) for (j,k),key in links.items() if slots[j] == slots[k]]
        delay = delta*slots.sum()/42
        def predict(label, network):
            _, costs, _, interactions = tabs[label]
            base = costs[zones, slots%42].sum()
            return base + sum(interactions[key][t] for key,t in overlap) if network else base
        if stats:
            model, label = policy.split("_")
            np.testing.assert_allclose(stats["objective"], predict(label, model=="PAIR")+delay,
                                       rtol=1e-6, atol=1e-5)
        costs = v2.week_cost(data, reduction(zones, slots, q, W), density=replay)
        rows.append(dict(policy=policy, **stats, **costs, delay=delay, crew_weeks=B*W,
                         saa_pred=predict("SAA", True), sep_saa_pred=predict("SAA", False),
                         overlap=len(overlap), slots=" ".join(map(str, slots)),
                         zones=" ".join(map(str, data.zones[zones]))))
    return pd.DataFrame(rows).assign(**dict(zip(KEY,instance)), rho_dens=J/(42*W*B),
                                    solver="HiGHS" if v2.offline else "Gurobi")


def truncate(raw, targets, tables, path, test):
    a = Data()
    eligible, _, q, _ = tables["SAA"]
    with np.load(TABLE / "scenarios.npz") as s:
        demand = s["demand"]
    a.sources.extend((x,a.margin168) for x in (demand[:1] if test else demand))
    previous = read(path)
    for instance, group in raw.groupby(KEY):
        if instance not in targets:
            continue
        pattern,J,B,seed,W,_ = instance
        zones = v2.jobs(eligible,a.distance,pattern,J,seed)
        for row in group[group.policy.isin(SAA)].itertuples():
            record = dict(zip(KEY,instance), policy=row.policy)
            if len(previous):
                match = previous[list(record)].eq(pd.Series(record)).all(axis=1)
                if (match & previous.slots.eq(row.slots) & previous.saa_pred.eq(row.saa_pred)).any():
                    continue
                previous = previous[~match]
            r = reduction(zones,np.fromstring(row.slots, dtype=int, sep=" "),q,W)
            full = [_cost(a,i,r)[0] for i in range(5,len(a.sources))]
            record.update(slots=row.slots, saa_pred=row.saa_pred, full_mean=np.mean(full),
                          error=row.saa_pred-np.mean(full), S=len(full))
            previous = pd.concat([previous,pd.DataFrame([record])],ignore_index=True)
            write(previous,path)


def launch(generate=v2.grid, density=True):
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--quick", action="store_true")
    if density:
        parser.add_argument("--tables-test", action="store_true")
        parser.add_argument("--truncation", type=int, default=0)
    args = parser.parse_args()
    test = density and args.tables_test
    folder = OUT / "test" if test else OUT
    folder.mkdir(parents=True,exist_ok=True)
    path = folder / ("density_raw.csv" if density else "tactical_raw.csv")
    instances = [("clustered",5,2,0,1,0)] if test else list(generate(args.quick))
    targets = [i for i in instances if i[3]==0]
    if density and not 0 <= args.truncation <= len(targets):
        parser.error(f"choose 0..{len(targets)} distinct cells")
    tables = load(test,density)
    raw = read(path)
    policies = SAA | {"SEP_MEAN","PAIR_MEAN","NIGHT"} if density else SAA
    done = set()
    if len(raw):
        for key,g in raw.groupby(KEY):
            if (len(g)==len(policies) and set(g.policy)==policies and g.solver.nunique()==1
                    and (args.offline or g.solver.eq("Gurobi").all())):
                done.add(key)
    pending = [i for i in instances if i not in done]
    print("Pending",len(pending),flush=True)
    if pending:
        workers = min(len(pending),max(1,(mp.cpu_count()-2)//2))
        with mp.Pool(workers,init,(tables,args.offline,density)) as pool:
            for batch in pool.imap_unordered(run,pending):
                raw = pd.concat([raw,batch],ignore_index=True).drop_duplicates(KEY+["policy"],keep="last")
                write(raw,path)
                print(batch[KEY+["policy","saa_pred","cost_out"]].to_string(index=False),flush=True)
    if density and args.truncation:
        truncate(raw,targets[:args.truncation],tables,folder/"truncation.csv",test)
    return raw


if __name__ == "__main__":
    launch()

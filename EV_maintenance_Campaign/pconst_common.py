"""Linked-overlap models and atomic checkpoints shared by both experiments."""
import multiprocessing as mp
import os
from contextlib import ExitStack

import numpy as np
import pandas as pd
import run_saa as saa

# PCONST_PLUS=1 runs only PCONSTP: per-pair weekly mean clipped at zero.
PLUS = os.environ.get("PCONST_PLUS") == "1"
CONSTANT = ("PCONSTP",) if PLUS else ("PCONST", "PCONSTH", "NOOVL")


def schedules(d, interaction, ends, B, W=1, delta=0, half=False):
    """Use weekly training inputs. Count overlaps only at identical absolute slots."""
    j, k = ends
    linear = np.tile(d, (1, W)) + delta * (np.arange(42*W) / 42)
    means = interaction.mean(axis=1)
    models = ("HALF", *CONSTANT) if half else CONSTANT
    for model in models:
        if model == "HALF":
            penalties = np.tile(.5 * interaction, (1, W))
        else:
            c = np.full(len(j), 1e4) if model == "NOOVL" else means
            if model == "PCONSTH":
                c = .5 * means
            if model == "PCONSTP":
                c = np.maximum(means, 0.)
            penalties = np.repeat(c[:, None], 42*W, axis=1)
        edges = list(zip(j, k, penalties))
        slots, stats = saa.v2.solve(linear, edges, B)["PAIR"]
        assert slots.shape == (len(d),) and ((0 <= slots) & (slots < 42*W)).all()
        assert np.bincount(slots).max() <= B
        e = np.flatnonzero(slots[j] == slots[k])
        t = slots[j[e]] % 42
        base = d[np.arange(len(d)), slots % 42].sum()
        full = base + interaction[e, t].sum()
        if model == "HALF":
            penalty = .5 * interaction[e, t].sum()
        elif model == "NOOVL":
            penalty = 1e4 * len(e)
        elif model == "PCONSTP":
            penalty = np.maximum(means[e], 0.).sum()
        else:
            penalty = means[e].sum() * (.5 if model == "PCONSTH" else 1.)
        delay = delta * slots.sum() / 42
        np.testing.assert_allclose(stats["objective"], base + penalty + delay,
                                   rtol=1e-6, atol=1e-5)
        own = base if model == "NOOVL" else base + penalty
        yield model, slots, stats, len(e), base, full, own, delay


def evaluate(path, keys, tasks, policies, run, init, args, offline, params=None, baseline=None):
    tasks = list(tasks)
    jobs = [(path, policies, run)]
    if baseline:
        jobs.insert(0, baseline)
    pool = None
    with ExitStack() as stack:
        for target, models, worker in jobs:
            batches, pending = checkpoint(target, keys, tasks, models, offline, params)
            if not pending:
                continue
            if pool is None:
                workers = min(len(pending), max(1, (mp.cpu_count()-2)//2))
                pool = stack.enter_context(mp.Pool(workers, init, args))
            for i, (task, batch) in enumerate(pool.imap_unordered(worker, pending), 1):
                batches[task] = batch
                saa.write(pd.concat(batches.values(), ignore_index=True), target)
                print(f"{i}/{len(pending)} {task}", flush=True)


def checkpoint(path, keys, tasks, policies, offline, params):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = saa.read(path)
    batches = dict(tuple(raw.groupby(keys, sort=False))) if len(raw) else {}
    solver = "HiGHS" if offline else "Gurobi"
    done = {key for key, g in batches.items()
            if len(g) == len(policies) and set(g.policy) == set(policies)
            and g.solver.eq(solver).all()
            and (params is None or g[list(params)].eq(pd.Series(params)).all().all())}
    pending = [task for task in tasks if task not in done]
    print(path.name, solver, "pending", len(pending), flush=True)
    return batches, pending

#!/usr/bin/env python3
"""Reproducible semi-synthetic maintenance experiments on UrbanEV.

Observed: February hourly zonal energy, prices, geography, and pre-February capacity proxies.
Synthetic: job identities, risks, release weeks, and maintenance schedules.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "UrbanEV"
OUT = HERE / "results"
FIG = HERE / "figures"


@dataclass
class Job:
    zone: int
    week: int
    risk: float
    predicted_risk: float


def load_data():
    volume = pd.read_csv(DATA / "volume.csv", parse_dates=["time"])
    service = pd.read_csv(DATA / "s_price.csv", parse_dates=["time"])
    zones = np.array([int(c) for c in volume.columns[1:]])
    train_mask = volume.time < "2023-02-01"
    test_mask = volume.time >= "2023-02-01"
    train = volume.loc[train_mask].iloc[:, 1:].to_numpy(float)
    actual = volume.loc[test_mask].iloc[:, 1:].to_numpy(float)
    margin = service.loc[test_mask].iloc[:, 1:].to_numpy(float)
    times = volume.loc[test_mask, "time"].reset_index(drop=True)
    distance = pd.read_csv(DATA / "distance.csv").to_numpy(float) / 1000.0
    info = pd.read_csv(DATA / "inf.csv")
    meta = info.groupby("TAZID").agg(
        longitude=("longitude", "mean"), latitude=("latitude", "mean"),
        piles=("charge_count", "sum"), stations=("station_id", "nunique"),
    ).reindex(zones)

    # A conservative empirical service envelope. Extremely sparse zones receive a
    # small positive capacity to avoid numerical degeneracy.
    capacity = np.nanpercentile(train, 95, axis=0)
    capacity = np.maximum(capacity, np.nanmean(train, axis=0) * 1.25)
    capacity = np.maximum(capacity, 5.0)

    # Hour-of-week forecast fitted only before February.
    train_times = volume.loc[train_mask, "time"]
    how = train_times.dt.dayofweek.to_numpy() * 24 + train_times.dt.hour.to_numpy()
    forecast_profile = np.vstack([
        np.nanmean(train[how == h], axis=0) for h in range(168)
    ])
    test_how = times.dt.dayofweek.to_numpy() * 24 + times.dt.hour.to_numpy()
    forecast = forecast_profile[test_how]
    return zones, times, actual, forecast, margin, capacity, distance, meta


def candidate_sets(distance: np.ndarray, k: int = 6, radius_km: float = 10.0):
    n = len(distance)
    candidates = []
    for i in range(n):
        order = np.argsort(distance[i])
        keep = [j for j in order if distance[i, j] <= radius_km][:k]
        if i not in keep:
            keep = [i] + keep[: k - 1]
        candidates.append(np.asarray(keep, dtype=int))
    return candidates


def simulate_response(
    demand: np.ndarray,
    closed: np.ndarray,
    capacity: np.ndarray,
    distance: np.ndarray,
    candidates: list[np.ndarray],
    home_bonus: float = 4.0,
    distance_scale: float = 3.0,
    wait_weight: float = 2.0,
    outside_utility: float = -2.5,
    iterations: int = 12,
):
    """Choice/congestion fixed point for one or more consecutive hours."""
    h_count, n = demand.shape
    assigned = np.zeros((h_count, n))
    outside = np.zeros(h_count)
    detour = np.zeros(h_count)
    wait = np.zeros((h_count, n))
    for _ in range(iterations):
        new_assigned = np.zeros_like(assigned)
        new_outside = np.zeros_like(outside)
        new_detour = np.zeros_like(detour)
        for i in range(n):
            js = candidates[i]
            open_mask = ~closed[:, js]
            utility = -distance[i, js][None, :] / distance_scale - wait[:, js] * wait_weight
            utility[:, js == i] += home_bonus
            utility = np.where(open_mask, utility, -1e6)
            expu = np.exp(np.clip(utility, -30, 20)) * open_mask
            outside_exp = np.exp(outside_utility)
            denom = outside_exp + expu.sum(axis=1)
            probs = expu / denom[:, None]
            p0 = outside_exp / denom
            flow = demand[:, i, None] * probs
            for c, j in enumerate(js):
                new_assigned[:, j] += flow[:, c]
            new_outside += demand[:, i] * p0
            new_detour += (flow * distance[i, js][None, :]).sum(axis=1)
        ratio = np.maximum(new_assigned - capacity[None, :], 0) / capacity[None, :]
        new_wait = ratio
        wait = 0.55 * wait + 0.45 * new_wait
        assigned = new_assigned
        outside = new_outside
        detour = new_detour
    overload = np.maximum(assigned - capacity[None, :], 0)
    served = np.minimum(assigned, capacity[None, :])
    return {
        "assigned": assigned,
        "served": served,
        "outside": outside,
        "detour": detour,
        "overload": overload,
        "wait": wait,
    }


def generate_jobs(seed: int, forecast: np.ndarray, capacity: np.ndarray, distance: np.ndarray,
                  jobs_per_week: int = 15, health_corr: float = 0.7,
                  pattern: str = "clustered"):
    rng = np.random.default_rng(seed)
    n = forecast.shape[1]
    utilization = forecast.mean(axis=0) / capacity
    # Maintenance candidates span utilization levels but exclude almost-unused blocks.
    eligible = np.flatnonzero(forecast.sum(axis=0) > np.percentile(forecast.sum(axis=0), 20))
    if pattern == "diffuse":
        chosen = rng.choice(eligible, size=4 * jobs_per_week, replace=False)
    else:
        remaining = set(map(int, eligible))
        selected = []
        for _week in range(4):
            centers = rng.choice(list(remaining), size=2, replace=False)
            weekly = []
            for center in centers:
                ordered = sorted(remaining, key=lambda z: distance[center, z])
                take = (jobs_per_week - len(weekly)) // (2 if len(weekly) == 0 else 1)
                for z in ordered:
                    if z not in weekly:
                        weekly.append(z)
                    if len(weekly) >= jobs_per_week:
                        break
            weekly = weekly[:jobs_per_week]
            selected.extend(weekly)
            remaining.difference_update(weekly)
        chosen = np.asarray(selected, dtype=int)
    true_score = rng.beta(2.2, 5.0, size=len(chosen)) + 0.15 * utilization[chosen]
    true_score = np.clip(true_score, 0.03, 0.95)
    noise = rng.normal(size=len(chosen))
    true_z = (true_score - true_score.mean()) / (true_score.std() + 1e-9)
    pred_z = health_corr * true_z + np.sqrt(max(0, 1 - health_corr**2)) * noise
    pred_score = 1 / (1 + np.exp(-pred_z))
    jobs = []
    for q, z in enumerate(chosen):
        jobs.append(Job(int(z), q // jobs_per_week, float(true_score[q]), float(pred_score[q])))
    return jobs


def independent_disruption(forecast, capacity, distance, candidates, zone, slot, duration):
    local = float(forecast[slot:slot + duration, zone].sum())
    js = candidates[zone]
    js = js[js != zone]
    if len(js) == 0:
        return 2.0 * local
    spare = np.maximum(
        capacity[js][None, :] - forecast[slot:slot + duration, js], 0
    ).sum()
    uncovered = max(local - float(spare), 0.0)
    mean_detour = float(np.average(distance[zone, js], weights=capacity[js]))
    # Fast screening surrogate. Final policy evaluation uses the full fixed point.
    return 2.0 * uncovered + 0.12 * local + 0.03 * local * mean_detour


def feasible(schedule, job_idx, slot, jobs, crew, duration):
    week = jobs[job_idx].week
    if slot < week * 168 or slot + duration > (week + 1) * 168:
        return False
    used = np.zeros(672, dtype=int)
    for q, s in schedule.items():
        if q == job_idx:
            continue
        used[s:s + duration] += 1
    return np.all(used[slot:slot + duration] < crew)


def make_schedule(policy, jobs, forecast, capacity, distance, candidates, crew=2, duration=4):
    schedule: dict[int, int] = {}
    cache = {}
    for week in range(4):
        idx = [q for q, job in enumerate(jobs) if job.week == week]
        if policy == "health_first":
            idx.sort(key=lambda q: jobs[q].predicted_risk, reverse=True)
        elif policy == "calendar":
            idx.sort(key=lambda q: jobs[q].zone)
        else:
            idx.sort(key=lambda q: jobs[q].predicted_risk, reverse=True)
        slots = list(range(week * 168, (week + 1) * 168 - duration + 1, duration))
        for q in idx:
            feasible_slots = [s for s in slots if feasible(schedule, q, s, jobs, crew, duration)]
            if policy in {"calendar", "health_first"}:
                chosen = feasible_slots[0]
            elif policy == "low_demand":
                chosen = min(feasible_slots, key=lambda s: forecast[s:s + duration, jobs[q].zone].sum())
            else:
                def score(s):
                    key = (jobs[q].zone, s)
                    if key not in cache:
                        cache[key] = independent_disruption(
                            forecast, capacity, distance, candidates, jobs[q].zone, s, duration
                        )
                    delay = s - week * 168
                    return cache[key] + 1.5 * jobs[q].predicted_risk * delay
                chosen = min(feasible_slots, key=score)
            schedule[q] = chosen

    if policy != "network_aware":
        return schedule

    # Network-aware local search adds the externality from simultaneous nearby closures.
    def objective(sc):
        total = 0.0
        items = list(sc.items())
        for q, s in items:
            key = (jobs[q].zone, s)
            if key not in cache:
                cache[key] = independent_disruption(
                    forecast, capacity, distance, candidates, jobs[q].zone, s, duration
                )
            total += cache[key] + 1.5 * jobs[q].predicted_risk * (s - jobs[q].week * 168)
        for a in range(len(items)):
            q, s = items[a]
            for b in range(a + 1, len(items)):
                r, v = items[b]
                overlap = max(0, min(s + duration, v + duration) - max(s, v))
                if overlap and distance[jobs[q].zone, jobs[r].zone] <= 5.0:
                    h0, h1 = max(s, v), min(s + duration, v + duration)
                    displaced = forecast[h0:h1, [jobs[q].zone, jobs[r].zone]].sum()
                    proximity = np.exp(-distance[jobs[q].zone, jobs[r].zone] / 3.0)
                    total += 1.0 * float(displaced) * proximity
        return float(total)

    current = objective(schedule)
    for _ in range(2):
        improved = False
        for q in range(len(jobs)):
            week = jobs[q].week
            candidates_s = range(week * 168, (week + 1) * 168 - duration + 1, duration)
            best_s, best_v = schedule[q], current
            for s in candidates_s:
                if s == schedule[q] or not feasible(schedule, q, s, jobs, crew, duration):
                    continue
                trial = dict(schedule); trial[q] = s
                value = objective(trial)
                if value < best_v - 1e-7:
                    best_s, best_v = s, value
            if best_s != schedule[q]:
                schedule[q] = best_s; current = best_v; improved = True
        if not improved:
            break
    return schedule


def evaluate(schedule, jobs, actual, margin, capacity, distance, candidates, duration=4):
    closed = np.zeros_like(actual, dtype=bool)
    for q, s in schedule.items():
        closed[s:s + duration, jobs[q].zone] = True
    sim = simulate_response(actual, closed, capacity, distance, candidates)
    baseline_closed = np.zeros_like(actual, dtype=bool)
    base = simulate_response(actual, baseline_closed, capacity, distance, candidates)
    realized_margin = float((sim["served"] * margin).sum())
    base_margin = float((base["served"] * margin).sum())
    risk_exposure = sum(jobs[q].risk * (s - jobs[q].week * 168) / 168 for q, s in schedule.items())
    expected_failures = risk_exposure * 0.12
    corrective_cost = expected_failures * 1800.0
    lost_margin = base_margin - realized_margin
    unserved = float(sim["outside"].sum() - base["outside"].sum())
    overload = float(sim["overload"].sum() - base["overload"].sum())
    detour = float(sim["detour"].sum() - base["detour"].sum())
    wait_abs = float((sim["wait"] * sim["assigned"]).sum() / max(sim["assigned"].sum(), 1))
    wait_base = float((base["wait"] * base["assigned"]).sum() / max(base["assigned"].sum(), 1))
    wait = wait_abs - wait_base
    total_cost = corrective_cost + lost_margin + 2.0 * unserved + overload + 0.03 * detour
    starts = np.array(list(schedule.values()))
    peak_share = float(np.mean(((starts % 24) >= 8) & ((starts % 24) < 20)))
    return {
        "total_cost": total_cost,
        "corrective_cost": corrective_cost,
        "expected_failures": expected_failures,
        "lost_margin": lost_margin,
        "unserved_kwh": unserved,
        "overload_kwh": overload,
        "detour_kwh_km": detour,
        "mean_wait_index": wait,
        "peak_start_share": peak_share,
    }


def run(args):
    OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
    zones, times, actual, forecast, margin, capacity, distance, meta = load_data()
    candidates = candidate_sets(distance)
    policies = ["calendar", "health_first", "low_demand", "independent", "network_aware"]
    rows, schedules = [], {}
    for seed in range(args.seeds):
        jobs = generate_jobs(seed, forecast, capacity, distance, args.jobs_per_week,
                             args.health_corr, args.job_pattern)
        for policy in policies:
            schedule = make_schedule(policy, jobs, forecast, capacity, distance, candidates,
                                     args.crew, args.duration)
            metrics = evaluate(schedule, jobs, actual, margin, capacity, distance, candidates,
                               args.duration)
            rows.append({"seed": seed, "policy": policy, "crew": args.crew,
                         "health_corr": args.health_corr, **metrics})
            if seed == 0:
                schedules[policy] = {str(q): int(s) for q, s in schedule.items()}
    raw = pd.DataFrame(rows)
    raw.to_csv(OUT / "central_raw.csv", index=False)
    summary = raw.groupby("policy").agg(
        **{f"{c}_mean": (c, "mean") for c in raw.columns if c not in {"seed", "policy", "crew", "health_corr"}},
        total_cost_sd=("total_cost", "std"),
    ).reset_index()
    summary.to_csv(OUT / "central_summary.csv", index=False)
    with (OUT / "seed0_schedules.json").open("w") as f:
        json.dump(schedules, f, indent=2)

    # Targeted crew and health-information sensitivity with fewer seeds if requested.
    sens_rows = []
    for crew in [1, 2, 3]:
        for corr in [0.5, 0.7, 0.9]:
            for seed in range(args.sensitivity_seeds):
                jobs = generate_jobs(1000 + seed, forecast, capacity, distance,
                                     args.jobs_per_week, corr, args.job_pattern)
                for policy in ["health_first", "independent", "network_aware"]:
                    sc = make_schedule(policy, jobs, forecast, capacity, distance, candidates,
                                       crew, args.duration)
                    met = evaluate(sc, jobs, actual, margin, capacity, distance, candidates,
                                   args.duration)
                    sens_rows.append({"seed": seed, "crew": crew, "health_corr": corr,
                                      "policy": policy, **met})
    sensitivity = pd.DataFrame(sens_rows)
    sensitivity.to_csv(OUT / "sensitivity_raw.csv", index=False)
    sensitivity.groupby(["crew", "health_corr", "policy"]).mean(numeric_only=True).reset_index().to_csv(
        OUT / "sensitivity_summary.csv", index=False
    )

    pattern_rows = []
    for pattern in ["clustered", "diffuse"]:
        for seed in range(args.pattern_seeds):
            jobs = generate_jobs(2000 + seed, forecast, capacity, distance,
                                 args.jobs_per_week, args.health_corr, pattern)
            for policy in ["independent", "network_aware"]:
                sc = make_schedule(policy, jobs, forecast, capacity, distance, candidates,
                                   args.crew, args.duration)
                met = evaluate(sc, jobs, actual, margin, capacity, distance, candidates,
                               args.duration)
                pattern_rows.append({"seed": seed, "pattern": pattern, "policy": policy, **met})
    pattern_df = pd.DataFrame(pattern_rows)
    pattern_df.to_csv(OUT / "pattern_raw.csv", index=False)
    pattern_df.groupby(["pattern", "policy"]).mean(numeric_only=True).reset_index().to_csv(
        OUT / "pattern_summary.csv", index=False
    )

    # Publication figures.
    order = policies
    means = raw.groupby("policy").total_cost.mean().reindex(order)
    ses = raw.groupby("policy").total_cost.sem().reindex(order)
    fig, ax = plt.subplots(figsize=(6.4, 3.7))
    ax.bar(range(len(order)), means / 1000, yerr=1.96 * ses / 1000, color="0.65", capsize=3)
    ax.set_xticks(range(len(order)), [p.replace("_", "\n") for p in order])
    ax.set_ylabel("Total evaluation cost (thousand RMB)")
    ax.set_title("Common-demand February backtest; 95% seed intervals")
    fig.tight_layout(); fig.savefig(FIG / "policy_cost.pdf"); fig.savefig(FIG / "policy_cost.png", dpi=180)

    pivot = sensitivity[sensitivity.policy == "network_aware"].groupby(
        ["crew", "health_corr"]).total_cost.mean().unstack()
    fig, ax = plt.subplots(figsize=(5.4, 3.8))
    im = ax.imshow(pivot.to_numpy() / 1000, aspect="auto", cmap="viridis")
    ax.set_xticks(range(len(pivot.columns)), [f"{v:.1f}" for v in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), pivot.index)
    ax.set_xlabel("Health-score rank correlation")
    ax.set_ylabel("Maintenance crews")
    cb = fig.colorbar(im, ax=ax); cb.set_label("Cost (thousand RMB)")
    fig.tight_layout(); fig.savefig(FIG / "crew_health_heatmap.pdf"); fig.savefig(FIG / "crew_health_heatmap.png", dpi=180)

    paired = pattern_df.pivot(index=["pattern", "seed"], columns="policy", values="total_cost").reset_index()
    paired["saving_percent"] = 100 * (paired["independent"] - paired["network_aware"]) / paired["independent"]
    plot = paired.groupby("pattern").saving_percent.agg(["mean", "sem"]).reindex(["clustered", "diffuse"])
    fig, ax = plt.subplots(figsize=(5.2, 3.5))
    ax.bar(range(2), plot["mean"], yerr=1.96 * plot["sem"], color=["0.35", "0.7"], capsize=4)
    ax.axhline(0, color="black", linewidth=0.7)
    ax.set_xticks(range(2), ["Clustered jobs", "Dispersed jobs"])
    ax.set_ylabel("Network-aware saving over independent (\%)")
    fig.tight_layout(); fig.savefig(FIG / "network_value_pattern.pdf"); fig.savefig(FIG / "network_value_pattern.png", dpi=180)

    config = vars(args) | {"hours": len(times), "zones": len(zones), "start": str(times.iloc[0]),
                           "end": str(times.iloc[-1])}
    with (OUT / "config.json").open("w") as f:
        json.dump(config, f, indent=2)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--sensitivity-seeds", type=int, default=6)
    parser.add_argument("--jobs-per-week", type=int, default=10)
    parser.add_argument("--crew", type=int, default=2)
    parser.add_argument("--duration", type=int, default=4)
    parser.add_argument("--health-corr", type=float, default=0.7)
    parser.add_argument("--job-pattern", choices=["clustered", "diffuse"], default="clustered")
    parser.add_argument("--pattern-seeds", type=int, default=10)
    run(parser.parse_args())

"""Rolling interaction forecasts and realized policy savings from cached tables."""
import argparse

import sensitivity as sens
import numpy as np
import pandas as pd


def ratio(a, b):
    return a / b if b else np.nan


def corr(x, y):
    x, y = x - x.mean(), y - y.mean()
    return ratio((x * y).sum(), np.sqrt((x * x).sum() * (y * y).sum()))


def scores(x, y):
    return (ratio((x * y).sum(), (x ** 2).sum()), corr(x, y),
            1 - ratio(((y - x) ** 2).sum(), (y ** 2).sum()))


def metrics(setting, w, I):
    n = 9 + w
    train, T = I[:n], I[n]
    Ihat = train.mean(0)
    mh, mt = Ihat.mean(1), T.mean(1)
    ah, at = Ihat - mh[:, None], T - mt[:, None]
    gh, gt = mh.mean(), mt.mean()
    beta_time, rho_time, skill_time = scores(ah, at)
    beta_pair, rho_pair, skill_pair = scores(mh - gh, mt - gt)

    def mse(pred):
        return np.mean((T - pred) ** 2)

    mse_pair, mse_pconst = mse(Ihat), mse(mh[:, None])
    np.testing.assert_allclose(mse_pair - mse_pconst,
                               ((ah ** 2).sum() - 2 * (ah * at).sum()) / T.size,
                               rtol=1e-8)
    noise = train.var(0, ddof=1).mean() / n
    signal = np.mean(ah ** 2)
    profiles = train - train.mean(2, keepdims=True)
    rho_week = np.mean([corr(x, y) for x, y in zip(profiles, profiles[1:])])
    beta_stationary = ratio(n * rho_week, 1 + (n - 1) * rho_week)

    p = np.arange(len(T))
    lo, hi = Ihat.argmin(1), Ihat.argmax(1)
    real_lo, real_hi = T[p, lo], T[p, hi]
    return dict(setting=setting, w=w, P=len(T), n=n,
                beta_time=beta_time, rho_time=rho_time, skill_time=skill_time,
                beta_pair=beta_pair, rho_pair=rho_pair, skill_pair=skill_pair,
                mse_zero=mse(0), mse_unif=mse(gh), mse_pconst=mse_pconst,
                mse_pair=mse_pair, mse_half=mse(0.5 * Ihat),
                mse_pconst_plus=mse(np.maximum(mh, 0)[:, None]),
                noise=noise, signal=signal, nsr=ratio(noise, signal),
                rho_week=rho_week, beta_stationary=beta_stationary,
                pred_lo=Ihat[p, lo].mean(), real_lo=real_lo.mean(),
                real_hi=real_hi.mean(), real_mean=mt.mean(),
                timing_gain=(real_hi - real_lo).mean())


def report(weekly, out):
    summary = weekly.drop(columns="w").groupby("setting", sort=False).mean()
    savings = pd.read_csv(out / "sens_pconst_summary.csv")
    savings = savings.pivot(index="setting", columns="policy", values="saving_pct")
    summary = summary.join(savings[["PAIR", "HALF", "PCONST"]].add_prefix("sav_"))
    gap = "gap_pair_minus_pconst"
    summary[gap] = summary.sav_PAIR - summary.sav_PCONST

    keys = ["setting", "w"]

    def costs(source, policies):
        raw = pd.read_csv(out / f"{source}_raw.csv", usecols=keys + ["policy", "oracle"])
        return raw.groupby(keys + ["policy"]).oracle.sum().unstack()[policies]

    pooled = costs("sensitivity", ["PAIR", "SEP"]).join(costs("sens_pconst", ["PCONST"]))
    weekly = weekly.join(100 * (pooled.PCONST - pooled.PAIR).div(pooled.SEP).rename(gap),
                         on=keys)
    lines = []
    for level, df, metric in [("Setting", summary, "skill_time"),
                              ("Setting", summary, "beta_time"),
                              ("Weekly", weekly, "skill_time")]:
        ranks = df[[metric, gap]].dropna().rank()
        rho = corr(ranks[metric].to_numpy(), ranks[gap].to_numpy())
        lines.append(f"- {level} Spearman ({len(ranks)} rows), {metric} vs {gap} = {rho:.3f}")
    print("\n".join(lines))
    summary = summary.reset_index()
    weekly.to_csv(out / "bias_variance.csv", index=False)
    summary.to_csv(out / "bias_variance_summary.csv", index=False)
    try:
        table = summary.to_markdown(index=False, floatfmt=".3f")
    except ImportError:  # pandas uses the optional tabulate package
        rows = [summary.columns, ["---"] * len(summary.columns)]
        rows.extend([name, *(f"{v:.3f}" for v in values)]
                    for name, *values in summary.itertuples(index=False, name=None))
        table = "\n".join("| " + " | ".join(row) + " |" for row in rows)
    (out / "bias_variance_summary.md").write_text(
        "# Bias and variance\n\n" + table + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Use reduced caches and test results")
    args = parser.parse_args()
    out = sens.OUT / "test" if args.test else sens.OUT
    rows = []
    for setting in (sens.TEST_SETTINGS if args.test else sens.SETTINGS):
        print(f"Analyzing {setting}", flush=True)
        try:
            data, eligible, q, index, D, I = sens.prepare(setting, args.test, build=False)
        except RuntimeError as exc:
            if not args.test or not str(exc).startswith("Missing or incomplete table"):
                raise
            print(f"{exc}. Selecting test pairs from the full cache.", flush=True)
            data, eligible, q, index, D, I = sens.prepare(setting, False, build=False)
            # Mirror sensitivity.prepare's test subset in original pair order.
            keys = np.asarray(list(index))
            zones = np.unique(keys[:4])[:5]
            I = I[:, np.isin(keys, zones).all(1)]
        I = np.asarray(I, dtype=np.float64)
        rows.extend(metrics(setting, w, I) for w in range(1, 5))
    report(pd.DataFrame(rows), out)


if __name__ == "__main__":
    main()

"""Common policy matching and Markdown output."""
import pandas as pd
from tabulate import tabulate

from common import atomic
from run_saa import read


def matched(base, extra, old, new, keys, tasks):
    expected = pd.DataFrame(tasks, columns=keys)
    frames = []
    counts = []
    for path, policies in ((base, old), (extra, new)):
        if not path.exists():
            raise FileNotFoundError(path)
        df = read(path)
        df = df[df.policy.isin(policies)].merge(expected, on=keys, validate="many_to_one")
        if df.duplicated(keys+["policy"]).any():
            raise ValueError(f"Duplicate policy keys in {path}")
        counts.append(len(df[keys].drop_duplicates()))
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    raw = raw[raw.groupby(keys).policy.transform("size") == len(old)+len(new)].copy()
    n = len(raw)//(len(old)+len(new))
    solvers = sorted(raw.solver.unique())
    coverage = (f"Matched {n} of {len(expected)} grid keys across all policies "
                f"({counts[0]} baseline keys, {counts[1]} additional keys). "
                f"Solvers used include {', '.join(solvers) or 'none'}.")
    if len(solvers) > 1:
        coverage += " This mixed-solver comparison is exploratory."
    print(coverage)
    return raw, coverage


def report(path, title, notes, tables):
    lines = ["# " + title, *notes]
    for heading, frame in tables:
        lines.extend(["## " + heading, tabulate(frame.astype(object).where(frame.notna(), None),
                      headers="keys", tablefmt="github", showindex=False, floatfmt=".6g",
                      missingval="NA")])
    with atomic(path) as tmp:
        tmp.write_text("\n\n".join(lines)+"\n", encoding="utf-8")

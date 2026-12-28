"""Historical demand with a common margin profile (prices vary little over time)."""
from common import Data, ROOT, atomic, np
import pandas as pd

OUT = ROOT / "tables_saa"


def main():
    data = Data()
    eligible = np.load(ROOT / "tables_v2/eligible.npy")
    volume = pd.read_csv(ROOT.parent / "Original/data/UrbanEV/volume.csv",
                         parse_dates=["time"], index_col="time").sort_index()
    volume = volume.loc[volume.index < "2023-02-01", list(map(str, data.zones))]
    assert volume.index.is_unique
    plan = data.demand168[:, eligible] > data.capacity[eligible]
    print("Planning exceedances", plan.sum(), "/", plan.size)
    starts, demand, report = [], [], []
    week = pd.Timedelta(days=7)
    for start in pd.date_range(volume.index.min().normalize(), "2023-01-31", freq="W-MON"):
        hours = pd.date_range(start, periods=168, freq="h")
        if start < volume.index.min() or hours[-1] > volume.index.max():
            print("Incomplete", start.date())
            continue
        if start < pd.Timestamp("2023-01-30") and start + week > pd.Timestamp("2023-01-16"):
            print("Excluded Spring Festival", start.date())
            continue
        x = volume.reindex(hours).to_numpy(float)
        if not np.isfinite(x).all() or x.min() < 0:
            raise ValueError(f"Missing or invalid demand in {start}")
        starts.append(str(start.date()))
        demand.append(x)
        report.append((starts[-1], x.sum()/data.demand168.sum(),
                       (x[:, eligible] > data.capacity[eligible]).mean()))
    OUT.mkdir(exist_ok=True)
    df = pd.DataFrame(report, columns=["week_start", "total_ratio", "saturation"])
    print(df.to_string(index=False), np.shape(demand))
    with atomic(OUT / "scenarios.npz") as tmp:
        np.savez(tmp, demand=np.stack(demand), week_starts=starts, zones=data.zones)
    with atomic(OUT / "scenarios.csv") as tmp:
        df.to_csv(tmp, index=False)


if __name__ == "__main__":
    main()

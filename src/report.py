"""Summarise everything in the lake into results/ and the README."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .readme import put_results
from .transform import LAKE

OUT = Path("results")


def main(lake=LAKE):
    OUT.mkdir(exist_ok=True)
    d = pd.read_parquet(lake / "daily_borough")
    h = pd.read_parquet(lake / "hourly_zone")
    d["pickup_date"] = pd.to_datetime(d.pickup_date.astype(str))
    b = d.groupby("pu_borough").agg(trips=("trips", "sum"), revenue=("revenue", "sum"), avg_fare=("avg_fare", "mean"),
                                    avg_speed_mph=("avg_speed_mph", "mean")).sort_values("trips", ascending=False).reset_index()
    hour = h.groupby("pickup_hour").trips.sum()
    top = h.groupby("pu_zone").trips.sum().nlargest(10).reset_index()
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    d.groupby("pickup_date").trips.sum().plot(ax=ax[0], title="Trips per day")
    hour.plot.bar(ax=ax[1], title="Trips by pickup hour")
    fig.tight_layout()
    fig.savefig(OUT / "demand.png", dpi=150)
    m = {"days": int(d.pickup_date.nunique()), "trips": int(d.trips.sum()), "revenue": float(d.revenue.sum())}
    (OUT / "metrics.json").write_text(json.dumps(m, indent=2))
    rep = f"""### Results

{m['days']} days · {m['trips']:,} clean trips · ${m['revenue']:,.0f} in fares and charges.

By pickup borough:

{b.to_markdown(index=False, floatfmt=',.2f')}

Busiest pickup zones:

{top.to_markdown(index=False)}

![demand](results/demand.png)
"""
    (OUT / "REPORT.md").write_text(rep)
    put_results(rep)
    print(rep)


if __name__ == "__main__":
    main()

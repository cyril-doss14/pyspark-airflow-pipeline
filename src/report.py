"""Summarise everything in the lake into results/ and the README."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .readme import put_results
from .transform import LAKE

OUT = Path("results")


def borough_totals(daily):
    daily = daily.assign(fare_sum=daily.avg_fare * daily.trips,
                         speed_sum=daily.avg_speed_mph * daily.trips)
    totals = daily.groupby("pu_borough").agg(
        trips=("trips", "sum"), revenue=("revenue", "sum"),
        fare_sum=("fare_sum", "sum"), speed_sum=("speed_sum", "sum"),
    )
    totals["avg_fare"] = totals.pop("fare_sum") / totals.trips
    totals["avg_speed_mph"] = totals.pop("speed_sum") / totals.trips
    return totals.sort_values("trips", ascending=False).reset_index()


def main(lake=LAKE, month=None):
    OUT.mkdir(exist_ok=True)
    d = pd.read_parquet(lake / "daily_borough")
    h = pd.read_parquet(lake / "hourly_zone")
    d["pickup_date"] = pd.to_datetime(d.pickup_date.astype(str))
    if month:
        d = d[d.pickup_date.dt.strftime("%Y-%m") == month].copy()
        h = h[pd.to_datetime(h.pickup_date.astype(str)).dt.strftime("%Y-%m") == month]
    if d.empty:
        raise ValueError(f"No trip aggregates found for {month or 'the requested period'}")
    b = borough_totals(d)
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--month")
    main(month=parser.parse_args().month)

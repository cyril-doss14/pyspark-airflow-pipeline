"""Summarise everything in the lake into results/ and the README."""
import argparse
import json
from pathlib import Path

from .readme import put_results
from .transform import LAKE

OUT = Path("results")


def borough_totals(daily):
    by_borough = {}
    for day in daily:
        total = by_borough.setdefault(day.pu_borough, {
            "trips": 0, "revenue": 0.0, "fare_sum": 0.0, "speed_sum": 0.0,
        })
        total["trips"] += day.trips
        total["revenue"] += day.revenue
        total["fare_sum"] += day.avg_fare * day.trips
        total["speed_sum"] += day.avg_speed_mph * day.trips
    rows = [
        {"pu_borough": borough, "trips": t["trips"], "revenue": t["revenue"],
         "avg_fare": t["fare_sum"] / t["trips"], "avg_speed_mph": t["speed_sum"] / t["trips"]}
        for borough, t in by_borough.items()
    ]
    return sorted(rows, key=lambda row: (-row["trips"], row["pu_borough"]))


def main(lake=LAKE, month=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    OUT.mkdir(exist_ok=True)
    d = pd.read_parquet(lake / "daily_borough")
    h = pd.read_parquet(lake / "hourly_zone")
    d["pickup_date"] = pd.to_datetime(d.pickup_date.astype(str))
    if month:
        d = d[d.pickup_date.dt.strftime("%Y-%m") == month].copy()
        h = h[pd.to_datetime(h.pickup_date.astype(str)).dt.strftime("%Y-%m") == month]
    if d.empty:
        raise ValueError(f"No trip aggregates found for {month or 'the requested period'}")
    b = pd.DataFrame(borough_totals(d.dropna(subset=["pu_borough"]).itertuples(index=False)))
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

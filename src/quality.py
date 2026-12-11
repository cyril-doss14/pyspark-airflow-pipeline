"""Data-quality gate run after the transform. Fails loudly so Airflow marks the task red."""
import argparse
import json
from pathlib import Path

from pyspark.sql import functions as F

from .transform import LAKE, spark


class QualityError(Exception):
    pass


def check(month: str, lake=LAKE, min_days=28, max_null_borough=0.01) -> dict:
    s = spark()
    d = s.read.parquet(str(lake / "daily_borough")).filter(F.date_format("pickup_date", "yyyy-MM") == month)
    t = s.read.parquet(str(lake / "trips_clean")).filter(F.date_format("pickup_date", "yyyy-MM") == month)
    days = d.select("pickup_date").distinct().count()
    n = t.count()
    null_b = t.filter(F.col("pu_borough").isNull()).count() / max(n, 1)
    neg = t.filter((F.col("total_amount") < 0) | (F.col("trip_distance") <= 0)).count()
    res = {"month": month, "days": days, "trips": n, "null_borough_share": null_b, "bad_rows": neg}
    problems = []
    if days < min_days:
        problems.append(f"only {days} days of data")
    if null_b > max_null_borough:
        problems.append(f"{null_b:.1%} trips without a borough")
    if neg:
        problems.append(f"{neg} rows with negative amounts or zero distance")
    if problems:
        raise QualityError("; ".join(problems))
    return res


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--month", default="2024-01")
    print(json.dumps(check(p.parse_args().month)))

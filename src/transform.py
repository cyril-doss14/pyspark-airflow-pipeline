"""Clean one month of trips, join zones, and write partitioned outputs.

Outputs (Parquet, partitioned by pickup_date so a re-run of one month only
replaces that month's partitions):
  data/lake/trips_clean/      cleaned trip-level data
  data/lake/daily_borough/    trips, revenue, average fare and speed per day and borough
  data/lake/hourly_zone/      demand per pickup zone and hour of day
"""
import argparse
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

LAKE = Path("data/lake")


def spark(app="taxi") -> SparkSession:
    return (SparkSession.builder.appName(app).master("local[*]")
            .config("spark.sql.shuffle.partitions", "16")
            .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
            .config("spark.sql.session.timeZone", "UTC").getOrCreate())


def clean(df: DataFrame, month: str) -> DataFrame:
    start = F.to_timestamp(F.lit(f"{month}-01"))
    end = F.add_months(start, 1)
    for c in ["tpep_pickup_datetime", "tpep_dropoff_datetime"]:
        df = df.withColumn(c, F.col(c).cast("timestamp"))  # TLC files may store TIMESTAMP_NTZ
    df = (df.withColumn("duration_min", (F.col("tpep_dropoff_datetime").cast("long") - F.col("tpep_pickup_datetime").cast("long")) / 60)
          .filter((F.col("tpep_pickup_datetime") >= start) & (F.col("tpep_pickup_datetime") < end))
          .filter(F.col("trip_distance").between(0.1, 100))
          .filter(F.col("fare_amount").between(2.5, 500))
          .filter(F.col("duration_min").between(1, 240))
          .filter(F.col("passenger_count").isNull() | F.col("passenger_count").between(1, 6)))
    return (df.withColumn("pickup_date", F.to_date("tpep_pickup_datetime"))
              .withColumn("pickup_hour", F.hour("tpep_pickup_datetime"))
              .withColumn("speed_mph", F.col("trip_distance") / (F.col("duration_min") / 60))
              .dropDuplicates(["VendorID", "tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID", "DOLocationID", "total_amount"]))


def with_zones(df: DataFrame, zones: DataFrame) -> DataFrame:
    z = zones.select(F.col("LocationID").alias("PULocationID"), F.col("Borough").alias("pu_borough"), F.col("Zone").alias("pu_zone"))
    return df.join(F.broadcast(z), "PULocationID", "left")


def daily_borough(df: DataFrame) -> DataFrame:
    return (df.groupBy("pickup_date", "pu_borough")
              .agg(F.count("*").alias("trips"), F.round(F.sum("total_amount"), 2).alias("revenue"),
                   F.round(F.avg("fare_amount"), 2).alias("avg_fare"), F.round(F.avg("speed_mph"), 2).alias("avg_speed_mph"),
                   F.round(F.avg(F.when(F.col("payment_type") == 1, F.col("tip_amount") / F.col("fare_amount"))), 4).alias("card_tip_rate")))


def hourly_zone(df: DataFrame) -> DataFrame:
    return df.groupBy("pickup_date", "pu_zone", "pickup_hour").agg(F.count("*").alias("trips"))


def run(month: str, raw=Path("data/raw"), lake=LAKE) -> dict:
    s = spark()
    trips = s.read.parquet(str(raw / f"yellow_tripdata_{month}.parquet"))
    zones = s.read.csv(str(raw / "taxi_zone_lookup.csv"), header=True, inferSchema=True)
    n_in = trips.count()
    c = with_zones(clean(trips, month), zones).cache()
    n_out = c.count()
    c.write.mode("overwrite").partitionBy("pickup_date").parquet(str(lake / "trips_clean"))
    daily_borough(c).write.mode("overwrite").partitionBy("pickup_date").parquet(str(lake / "daily_borough"))
    hourly_zone(c).write.mode("overwrite").partitionBy("pickup_date").parquet(str(lake / "hourly_zone"))
    return {"month": month, "rows_in": n_in, "rows_out": n_out, "dropped_share": 1 - n_out / max(n_in, 1)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--month", default="2024-01")
    print(run(p.parse_args().month))

# PySpark pipeline with Airflow

A monthly batch pipeline over **NYC yellow-taxi trips** (about 3 million rows a month): download → clean and enrich with **PySpark** → partitioned Parquet "lake" → data-quality gate → report, orchestrated by an **Airflow** DAG.

## Data

The [NYC Taxi & Limousine Commission trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page): one Parquet file per month, plus the taxi-zone lookup, from the TLC's public bucket. No account is needed.

## Pipeline

```
download ──► transform (Spark) ──► quality_gate ──► report
```

- **Clean**: keep trips inside the month, 0.1–100 miles, $2.50–$500 fares, 1–240 minutes and 1–6 passengers, and drop exact duplicates.
- **Enrich**: broadcast-join pickup zones and boroughs, and add speed, pickup date and hour.
- **Write**: Parquet partitioned by `pickup_date` with dynamic partition overwrite, so re-running a month replaces only that month.
  - `trips_clean/`: the cleaned trips.
  - `daily_borough/`: trips, revenue, average fare, average speed and card tip rate per day and borough.
  - `hourly_zone/`: demand per zone and hour.
- **Quality gate**: fails the run if any days are missing, if more than 1% of trips have no borough, or if any bad amounts got through.
- **Airflow**: `dags/nyc_taxi_monthly.py` runs monthly with retries, processes the month published two months earlier, and every task is safe to re-run.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
make setup             # PySpark needs Java 11 or 17 installed
make run MONTH=2024-01 # whole pipeline for one month, writes results/ and updates this README
make test              # Spark unit tests on small in-memory data
make airflow           # optional: local Airflow UI at http://localhost:8080 with the DAG loaded
```

## Results

<!-- RESULTS:START -->
_Run `make run` to fill this section with your numbers._
<!-- RESULTS:END -->

## Design notes

- Partitioning by date keeps month re-runs cheap and lets downstream queries skip whole folders.
- The zone table is tiny, so it's broadcast to every executor instead of being shuffled.
- The quality gate raises an exception, so Airflow marks the run failed and doesn't publish a bad month.

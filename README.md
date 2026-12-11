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
### Results

31 days · 2,825,472 clean trips · $77,254,630 in fares and charges.

By pickup borough:

| pu_borough    |   trips |       revenue |   avg_fare |   avg_speed_mph |
|:--------------|--------:|--------------:|-----------:|----------------:|
| Manhattan     | 2535188 | 57,708,693.95 |      14.91 |           10.18 |
| Queens        |  253113 | 18,328,742.59 |      52.86 |           24.87 |
| Brooklyn      |   21852 |    726,944.17 |      28.89 |           12.52 |
| Unknown       |    9101 |    246,665.84 |      18.71 |           11.77 |
| Bronx         |    5692 |    202,139.16 |      32.44 |           13.16 |
| N/A           |     480 |     37,874.71 |      68.21 |           28.02 |
| Staten Island |      31 |      2,172.98 |      53.52 |           27.18 |
| EWR           |      15 |      1,396.63 |      74.61 |           32.41 |

Busiest pickup zones:

| pu_zone                      |   trips |
|:-----------------------------|--------:|
| Midtown Center               |  138159 |
| Upper East Side South        |  138121 |
| JFK Airport                  |  135759 |
| Upper East Side North        |  132030 |
| Midtown East                 |  102994 |
| Times Sq/Theatre District    |  101438 |
| Penn Station/Madison Sq West |  100587 |
| Lincoln Square East          |  100200 |
| LaGuardia Airport            |   86758 |
| Upper West Side South        |   85153 |

![demand](results/demand.png)

The January 2024 NYC TLC input contained 2,964,624 trips. The pipeline retained 2,825,472 across all 31 days. The quality gate found zero rows with invalid amounts or distances and zero null boroughs. Three tests passed. The run used the local Makefile with Spark. The Airflow service was outside this run.
<!-- RESULTS:END -->

## Design notes

- Partitioning by date keeps month re-runs cheap and lets downstream queries skip whole folders.
- The zone table is tiny, so it's broadcast to every executor instead of being shuffled.
- The quality gate raises an exception, so Airflow marks the run failed and doesn't publish a bad month.

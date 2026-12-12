# PySpark and Airflow Taxi Pipeline

A monthly NYC taxi pipeline with partitioned Parquet and a quality gate.

## Key results

<!-- KEY:START -->
| Metric | Value |
|---|---:|
| Clean trips | 2,825,472 |
| Days covered | 31 |
| Total fares and charges | $77,254,630.03 |
<!-- KEY:END -->

![NYC taxi trip volume by date and hour](results/demand.png)

[![GitHub Actions](https://github.com/cyril-doss14/pyspark-airflow-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/cyril-doss14/pyspark-airflow-pipeline/actions/workflows/ci.yml) ![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB) [![MIT licence](https://img.shields.io/badge/Licence-MIT-28704A)](LICENSE)

## Problem

Build an auditable batch pipeline that can reprocess a month without replacing other periods.

## Data

[NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) and the public taxi-zone lookup.

## Approach

Clean and enrich records in PySpark, write date partitions, validate the month, then aggregate demand. The Airflow DAG defines the same task order.

## Results

<!-- RESULTS:START -->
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


The January 2024 NYC TLC input contained 2,964,624 trips. The pipeline retained 2,825,472 across all 31 days. The quality gate found zero rows with invalid amounts or distances and zero null boroughs. Three tests passed. The run used the local Makefile with Spark. The Airflow service was outside this run.
<!-- RESULTS:END -->

## What I'd do next

Run the DAG in an Airflow environment and verify a month retry, cross-month isolation and alerting.

## How to run

Use Java 17 and Python 3.11. The Makefile runs the pipeline with local Spark. An Airflow scheduler run is outside the reported benchmark.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
make setup
make run MONTH=2024-01
make test
```

Metrics and charts go to `results/`. Runs update the results in this README.

## What I learned

- I use calendar-month arithmetic for published monthly data.
- I weight monthly averages by trip volume.
- I put validation before the reporting task so a failed batch cannot publish a report.

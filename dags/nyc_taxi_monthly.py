"""Monthly NYC taxi pipeline: download → transform (Spark) → quality gate → report.

The TLC publishes each month's data about two months later, so the run for
logical month M processes month M-2. Each task is idempotent: re-running a month
overwrites only that month's partitions.
"""
import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT = os.environ.get("TAXI_PROJECT_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MONTH = "{{ macros.ds_format(macros.ds_add(ds, -60), '%Y-%m-%d', '%Y-%m') }}"

with DAG(
    dag_id="nyc_taxi_monthly",
    start_date=datetime(2024, 3, 1),
    schedule="@monthly",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=10)},
    tags=["spark", "portfolio"],
) as dag:
    cd = f"cd {PROJECT} && "
    download = BashOperator(task_id="download", bash_command=cd + f"python -m src.download --month {MONTH}")
    transform = BashOperator(task_id="transform", bash_command=cd + f"python -m src.transform --month {MONTH}")
    quality = BashOperator(task_id="quality_gate", bash_command=cd + f"python -m src.quality --month {MONTH}")
    report = BashOperator(task_id="report", bash_command=cd + "python -m src.report")
    download >> transform >> quality >> report

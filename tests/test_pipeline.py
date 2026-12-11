from datetime import datetime

import pytest
from pyspark.sql import Row

from src.transform import clean, daily_borough, spark, with_zones


@pytest.fixture(scope="module")
def s():
    return spark("tests")


def trip(**k):
    base = dict(VendorID=1, tpep_pickup_datetime=datetime(2024, 1, 5, 8, 0), tpep_dropoff_datetime=datetime(2024, 1, 5, 8, 20),
                passenger_count=1.0, trip_distance=3.0, PULocationID=1, DOLocationID=2, payment_type=1,
                fare_amount=15.0, tip_amount=3.0, total_amount=20.0)
    base.update(k)
    return Row(**base)


def test_clean_drops_bad_rows(s):
    rows = [trip(), trip(trip_distance=0.0), trip(fare_amount=-5.0), trip(tpep_pickup_datetime=datetime(2023, 12, 31, 23)),
            trip(tpep_dropoff_datetime=datetime(2024, 1, 5, 13, 0)), trip()]  # last is an exact duplicate
    out = clean(s.createDataFrame(rows), "2024-01")
    assert out.count() == 1


def test_daily_borough(s):
    df = clean(s.createDataFrame([trip(), trip(VendorID=2), trip(PULocationID=3, total_amount=30.0)]), "2024-01")
    zones = s.createDataFrame([Row(LocationID=1, Borough="Manhattan", Zone="A"), Row(LocationID=3, Borough="Queens", Zone="B")])
    d = {r.pu_borough: r for r in daily_borough(with_zones(df, zones)).collect()}
    assert d["Manhattan"].trips == 2 and d["Queens"].revenue == 30.0 and d["Manhattan"].card_tip_rate == 0.2

from types import SimpleNamespace

import pytest

from src.report import borough_totals


def test_borough_averages_are_weighted_by_trips():
    daily = [
        SimpleNamespace(pu_borough="Queens", trips=1, revenue=5, avg_fare=5, avg_speed_mph=10),
        SimpleNamespace(pu_borough="Queens", trips=9, revenue=135, avg_fare=15, avg_speed_mph=20),
    ]
    result = borough_totals(daily)[0]
    assert result["avg_fare"] == pytest.approx(14)
    assert result["avg_speed_mph"] == pytest.approx(19)

import pandas as pd
import pytest

from src.report import borough_totals


def test_borough_averages_are_weighted_by_trips():
    daily = pd.DataFrame({
        "pu_borough": ["Queens", "Queens"], "trips": [1, 9],
        "revenue": [5, 135], "avg_fare": [5, 15], "avg_speed_mph": [10, 20],
    })
    result = borough_totals(daily).iloc[0]
    assert result.avg_fare == pytest.approx(14)
    assert result.avg_speed_mph == pytest.approx(19)

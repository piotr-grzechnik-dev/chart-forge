import pandas as pd
import pytest


@pytest.fixture
def bars():
    return pd.DataFrame(
        {
            "open": [10, 11, 12, 13, 14, 15],
            "high": [12, 13, 14, 15, 16, 17],
            "low": [9, 10, 11, 12, 13, 14],
            "close": [11, 12, 13, 14, 15, 16],
            "volume": [1, 2, 3, 4, 5, 6],
        },
        index=pd.date_range("2026-01-05T10:00:00Z", periods=6, freq="min", name="timestamp"),
    )

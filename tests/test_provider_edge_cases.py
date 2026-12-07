"""Edge-case tests for the Sharadar provider.

Verifies that:
1. _build_df keeps a missing SF1 value as None.
2. get_dividends keeps the fiscal period of a row with a missing or zero
   input and gives NaN for it.

All tests are pure unit tests — no network calls.
"""

import pandas as pd
import pytest

from meridian_provider_sharadar.provider import (
    INCOME_STMT_MAP,
    SharadarProvider,
    _bare_ticker,
    _build_df,
    _cache_identity,
    _write_cache,
)


def _make_provider(tmp_path, api_key="test-key"):
    """Create a SharadarProvider with test API key and temp cache dir."""
    return SharadarProvider(api_key=api_key, cache_dir=str(tmp_path))


def _write_sf1_cache(tmp_path, ticker, rows):
    """Pre-populate the SF1 cache for a ticker."""
    bare = _bare_ticker(ticker)
    _write_cache(
        str(tmp_path),
        f"{bare}_sf1",
        {
            "rows": [
                {
                    "ticker": bare,
                    "dimension": "MRY",
                    "reportperiod": row.get("reportperiod", row.get("calendardate")),
                    **row,
                }
                for row in rows
            ]
        },
        identity=_cache_identity(table="SF1", ticker=ticker, dimension="MRY"),
    )


class TestNaNHandling:
    """NaN / None values in SF1 data are handled safely."""

    def test_latest_nan_ncfdiv_preserves_fiscal_period_and_fails_closed(self, tmp_path):
        _write_sf1_cache(
            tmp_path,
            "NANTEST",
            [
                {"calendardate": "2024-12-31", "ncfdiv": None, "shareswa": 100_000_000},
                {"calendardate": "2023-12-31", "ncfdiv": -50_000_000, "shareswa": 100_000_000},
            ],
        )
        p = _make_provider(tmp_path)
        divs = p.get_dividends("NANTEST")
        assert len(divs) == 2
        assert divs.iloc[0] == pytest.approx(0.5)
        assert pd.isna(divs.iloc[-1])

    def test_latest_nan_shareswa_preserves_fiscal_period_and_fails_closed(self, tmp_path):
        _write_sf1_cache(
            tmp_path,
            "NANSH",
            [
                {"calendardate": "2024-12-31", "ncfdiv": -50_000_000, "shareswa": None},
                {"calendardate": "2023-12-31", "ncfdiv": -50_000_000, "shareswa": 100_000_000},
            ],
        )
        p = _make_provider(tmp_path)
        divs = p.get_dividends("NANSH")
        assert len(divs) == 2
        assert divs.iloc[0] == pytest.approx(0.5)
        assert pd.isna(divs.iloc[-1])

    def test_build_df_none_values_become_none(self):
        """SF1 row with None for a mapped field produces None in the DataFrame."""
        rows = [
            {"reportperiod": "2024-12-31", "revenue": 1_000_000, "netinc": None},
        ]
        result = _build_df(rows, INCOME_STMT_MAP)
        assert not result.empty
        val = result.loc["Net Income"].iloc[0]
        assert val is None


class TestZeroShares:
    """Zero shares are handled safely in dividend calculations."""

    def test_latest_zero_shares_preserves_fiscal_period_and_fails_closed(self, tmp_path):
        _write_sf1_cache(
            tmp_path,
            "ZEROSH",
            [
                {"calendardate": "2024-12-31", "ncfdiv": -100_000_000, "shareswa": 0},
                {"calendardate": "2023-12-31", "ncfdiv": -100_000_000, "shareswa": 50_000_000},
            ],
        )
        p = _make_provider(tmp_path)
        divs = p.get_dividends("ZEROSH")
        assert len(divs) == 2
        assert divs.iloc[0] == pytest.approx(2.0)
        assert pd.isna(divs.iloc[-1])

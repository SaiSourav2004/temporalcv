"""
The FRED and M3 loaders, with the remote call replaced at its boundary.

No test here touches the network, and none needs ``fredapi`` or ``datasetsforecast``:
a stand-in module is placed in ``sys.modules`` for the duration of a test.

* ``fredapi.Fred.get_series(series_id, observation_start, observation_end)`` returns a
  pandas Series indexed by observation date, with ``NaN`` where FRED publishes ``"."``
  (fredapi 0.5.2, ``fred.py``). ``FakeFred`` returns such Series from a table.
* ``datasetsforecast.m3.M3.load(directory, group)`` looks ``group`` up, case-sensitively,
  among ``'Yearly'``, ``'Quarterly'``, ``'Monthly'``, ``'Other'``, raises
  ``Exception("Unknown group ...")`` otherwise, and returns a frame with the columns
  ``unique_id``, ``ds``, ``y`` sorted by ``unique_id`` and ``ds`` (datasetsforecast 1.1.0,
  ``m3.py`` and ``utils.py``). ``FakeM3`` keeps that contract.

The expected arrays are built from the fabricated observations by plain rules written
out in each test. Findings: audit of 2026-12-08, 16 X13 (FRED) and 16 G12 (M3).
"""

from __future__ import annotations

import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

from temporalcv.benchmarks.fred import load_fred_rates
from temporalcv.benchmarks.monash import load_m3, load_m4

# =============================================================================
# FRED
# =============================================================================


class FakeFred:
    """Stands in for ``fredapi.Fred``; serves ``table`` and records each request."""

    table: dict[str, pd.Series] = {}
    requests: list[tuple[str, Any, Any]] = []

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key

    def get_series(
        self, series_id: str, observation_start: Any = None, observation_end: Any = None
    ) -> pd.Series:
        FakeFred.requests.append((series_id, observation_start, observation_end))
        return FakeFred.table[series_id].copy()


@pytest.fixture
def fred(monkeypatch: pytest.MonkeyPatch) -> Iterator[dict[str, pd.Series]]:
    """Install the stand-in ``fredapi`` and return the table it serves."""
    module = types.ModuleType("fredapi")
    module.Fred = FakeFred  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "fredapi", module)
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    FakeFred.table, FakeFred.requests = {}, []
    yield FakeFred.table
    FakeFred.table, FakeFred.requests = {}, []


def _daily(k: int, n: int, start: str = "2024-01-01") -> pd.Series:
    """Series ``k`` on ``n`` consecutive days: the value on day ``t`` is ``100 k + t``."""
    return pd.Series(100.0 * k + np.arange(n), index=pd.date_range(start, periods=n, freq="D"))


def _business_days(k: int, start: str, end: str) -> pd.Series:
    """Series ``k`` on the Mondays to Fridays from ``start`` to ``end``: value ``100 k + t``."""
    days = [d for d in pd.date_range(start, end, freq="D") if d.weekday() < 5]
    return pd.Series(100.0 * k + np.arange(len(days)), index=pd.DatetimeIndex(days))


def _dates(timestamps: np.ndarray | None) -> list[str]:
    assert timestamps is not None
    return [str(d) for d in np.asarray(timestamps).astype("datetime64[D]")]


class TestFredSeveralSeries:
    """Several series come back as ``(n_series, n_obs)``, one column per shared date."""

    def test_two_aligned_series_keep_time_on_the_last_axis(self, fred: dict[str, Any]) -> None:
        """The audit's case: two daily series of 20 days. Before: "leaves only -14"."""
        fred.update(A=_daily(1, 20), B=_daily(2, 20))

        ds = load_fred_rates(["A", "B"], frequency="D", api_key="k")

        assert ds.values.shape == (2, 20)
        np.testing.assert_array_equal(ds.values[0], 100.0 + np.arange(20))
        np.testing.assert_array_equal(ds.values[1], 200.0 + np.arange(20))
        assert ds.n_obs == 20
        assert ds.metadata.n_series == 2
        assert ds.metadata.total_observations == 40
        assert ds.metadata.train_end_idx == 16  # int(20 * 0.8)
        assert ds.metadata.name == "fred_multi"
        assert ds.metadata.characteristics["series_ids"] == ["A", "B"]

    def test_the_split_cuts_time_not_series(self, fred: dict[str, Any]) -> None:
        """Train is the first 16 days of both series; the test set starts on 17 January."""
        fred.update(A=_daily(1, 20), B=_daily(2, 20))

        ds = load_fred_rates(["A", "B"], frequency="D", api_key="k")
        train, test = ds.get_train_test_split()

        np.testing.assert_array_equal(train, [100.0 + np.arange(16), 200.0 + np.arange(16)])
        np.testing.assert_array_equal(test, [[116, 117, 118, 119], [216, 217, 218, 219]])
        assert _dates(ds.timestamps)[15:17] == ["2024-01-16", "2024-01-17"]
        assert _dates(ds.timestamps) == [f"2024-01-{day:02d}" for day in range(1, 21)]

    def test_more_series_than_dates_is_still_split_along_time(self, fred: dict[str, Any]) -> None:
        """60 series of 40 days. Before: shape (40, 60), split silently along the series."""
        ids = [f"S{k}" for k in range(60)]
        fred.update({name: _daily(k, 40) for k, name in enumerate(ids)})

        ds = load_fred_rates(ids, frequency="D", api_key="k")
        train, test = ds.get_train_test_split()

        assert ds.values.shape == (60, 40)
        assert (train.shape, test.shape) == ((60, 32), (60, 8))
        assert ds.n_obs == 40
        assert ds.metadata.total_observations == 2400
        np.testing.assert_array_equal(ds.values[:, 0], 100.0 * np.arange(60))  # day 0, all series
        np.testing.assert_array_equal(ds.values[59], 5900.0 + np.arange(40))  # series 59, all days

    def test_three_series_keep_the_order_given(self, fred: dict[str, Any]) -> None:
        fred.update(A=_daily(1, 30), B=_daily(2, 30), C=_daily(3, 30))

        ds = load_fred_rates(["C", "A", "B"], frequency="D", api_key="k")

        np.testing.assert_array_equal(ds.values[:, 0], [300.0, 100.0, 200.0])
        assert ds.metadata.characteristics["series_ids"] == ["C", "A", "B"]


class TestFredDates:
    """Dates decide which observations are stacked; they are returned as ``timestamps``."""

    def test_series_shifted_by_two_days_raise(self, fred: dict[str, Any]) -> None:
        """Before, A on 1 January was paired with B on 3 January, with no warning."""
        fred.update(A=_daily(1, 20), B=_daily(2, 20, start="2024-01-03"))

        with pytest.raises(ValueError, match="do not cover the same dates") as excinfo:
            load_fred_rates(["A", "B"], frequency="D", api_key="k")

        message = str(excinfo.value)
        assert "'A'" in message and "'B'" in message
        assert "2024-01-01 to 2024-01-20" in message and "2024-01-03 to 2024-01-22" in message
        assert "2 dates are missing from 'B' and 2 are in it alone" in message

    def test_a_shorter_series_raises(self, fred: dict[str, Any]) -> None:
        fred.update(A=_daily(1, 20), B=_daily(2, 18))

        with pytest.raises(ValueError, match="2 dates are missing from 'B' and 0 are in it alone"):
            load_fred_rates(["A", "B"], frequency="D", api_key="k")

    def test_the_third_series_is_checked_too(self, fred: dict[str, Any]) -> None:
        fred.update(A=_daily(1, 20), B=_daily(2, 20), C=_daily(3, 20, start="2024-01-02"))

        with pytest.raises(ValueError, match="'A' and 'C' do not cover the same dates"):
            load_fred_rates(["A", "B", "C"], frequency="D", api_key="k")

    def test_a_date_missing_in_one_series_is_dropped_from_all(self, fred: dict[str, Any]) -> None:
        """A has no value on day 5 and B none on day 9 (a holiday, say): 18 dates remain."""
        a, b = _daily(1, 20), _daily(2, 20)
        a.iloc[5] = np.nan
        b.iloc[9] = np.nan
        fred.update(A=a, B=b)
        kept = [t for t in range(20) if t not in (5, 9)]

        ds = load_fred_rates(["A", "B"], frequency="D", api_key="k")

        assert ds.values.shape == (2, 18)
        np.testing.assert_array_equal(ds.values[0], 100.0 + np.array(kept))
        np.testing.assert_array_equal(ds.values[1], 200.0 + np.array(kept))
        assert _dates(ds.timestamps) == [f"2024-01-{t + 1:02d}" for t in kept]
        assert ds.metadata.train_end_idx == 14  # int(18 * 0.8)

    def test_no_date_with_every_series_raises(self, fred: dict[str, Any]) -> None:
        a, b = _daily(1, 20), _daily(2, 20)
        a.iloc[::2] = np.nan
        b.iloc[1::2] = np.nan
        fred.update(A=a, B=b)

        with pytest.raises(ValueError, match="No date between .* has a value for every one"):
            load_fred_rates(["A", "B"], frequency="D", api_key="k")

    def test_a_series_without_observations_raises_by_name(self, fred: dict[str, Any]) -> None:
        """fredapi returns an empty Series when the range holds no observation."""
        fred.update(A=_daily(1, 20), B=pd.Series({}, dtype=float))

        with pytest.raises(ValueError, match="no observations for 'B' between 2024-01-01 and"):
            load_fred_rates(["A", "B"], start="2024-01-01", end="2024-01-20", api_key="k")

    def test_an_empty_list_of_series_raises(self, fred: dict[str, Any]) -> None:
        with pytest.raises(ValueError, match="at least one FRED series"):
            load_fred_rates([], api_key="k")


class TestFredResampling:
    """``'W'`` and ``'M'`` keep the last available observation of each week and month."""

    def test_weekly_takes_the_last_observation_of_each_week_ending_friday(
        self, fred: dict[str, Any]
    ) -> None:
        """Ten weeks of business days. A has no value on the Friday of week 3."""
        a = _business_days(1, "2024-01-01", "2024-03-08")  # 50 days; day t is weekday t % 5
        b = _business_days(2, "2024-01-01", "2024-03-08")
        a.iloc[14] = np.nan  # Friday 19 January
        fred.update(A=a, B=b)
        fridays = 4 + 5 * np.arange(10)  # positions of the Fridays
        expected_a = 100.0 + fridays
        expected_a[2] = 113.0  # week 3: Thursday is the last day with a value

        ds = load_fred_rates(["A", "B"], frequency="W", api_key="k")

        assert ds.values.shape == (2, 10)
        np.testing.assert_array_equal(ds.values[0], expected_a)
        np.testing.assert_array_equal(ds.values[1], 200.0 + fridays)
        assert _dates(ds.timestamps)[:3] == ["2024-01-05", "2024-01-12", "2024-01-19"]
        assert _dates(ds.timestamps)[-1] == "2024-03-08"
        assert (ds.metadata.frequency, ds.metadata.horizon) == ("W", 2)
        assert ds.metadata.train_end_idx == 8

    def test_monthly_puts_a_daily_and_a_monthly_series_on_month_ends(
        self, fred: dict[str, Any]
    ) -> None:
        """A is daily; B is monthly and dated the first of the month, as FEDFUNDS is.

        Before, on a pandas older than 2.2 this raised "Invalid frequency: ME".
        """
        a = _business_days(1, "2024-01-01", "2024-06-28")
        months = pd.to_datetime([f"2024-{m:02d}-01" for m in range(1, 7)])
        fred.update(A=a, B=pd.Series(np.arange(6.0) + 5.0, index=months))
        last_of_month = [float(a[a.index.month == m].iloc[-1]) for m in range(1, 7)]

        ds = load_fred_rates(["A", "B"], frequency="M", api_key="k")

        assert ds.values.shape == (2, 6)
        np.testing.assert_array_equal(ds.values[0], last_of_month)
        np.testing.assert_array_equal(ds.values[1], [5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        assert _dates(ds.timestamps) == [
            "2024-01-31",
            "2024-02-29",
            "2024-03-31",
            "2024-04-30",
            "2024-05-31",
            "2024-06-30",
        ]
        assert (ds.metadata.frequency, ds.metadata.horizon) == ("M", 1)

    def test_a_monthly_series_does_not_stack_with_a_weekly_calendar(
        self, fred: dict[str, Any]
    ) -> None:
        """At ``'W'`` a monthly series ends weeks before a daily one: the loader says so."""
        months = pd.to_datetime([f"2024-{m:02d}-01" for m in range(1, 7)])
        fred.update(
            A=_business_days(1, "2024-01-01", "2024-06-28"),
            B=pd.Series(np.arange(6.0), index=months),
        )

        with pytest.raises(ValueError, match="do not cover the same dates at frequency 'W'"):
            load_fred_rates(["A", "B"], frequency="W", api_key="k")


class TestFredOneSeries:
    """One series is a vector, as before, and now carries its dates."""

    def test_values_split_and_dates(self, fred: dict[str, Any]) -> None:
        a = _daily(1, 20)
        a.iloc[3] = np.nan
        fred.update(A=a)
        kept = [t for t in range(20) if t != 3]

        ds = load_fred_rates("A", frequency="D", api_key="k")
        train, test = ds.get_train_test_split()

        assert ds.values.shape == (19,)
        np.testing.assert_array_equal(ds.values, 100.0 + np.array(kept))
        assert (train.shape, test.shape) == ((15,), (4,))  # int(19 * 0.8) = 15
        assert ds.metadata.name == "fred_A"
        assert ds.metadata.total_observations == 19
        assert _dates(ds.timestamps) == [f"2024-01-{t + 1:02d}" for t in kept]

    def test_each_series_is_requested_once_with_the_dates_given(self, fred: dict[str, Any]) -> None:
        fred.update(A=_daily(1, 20), B=_daily(2, 20))

        ds = load_fred_rates(
            ["A", "B"], start="2024-01-01", end="2024-01-20", frequency="D", api_key="k"
        )

        assert FakeFred.requests == [
            ("A", "2024-01-01", "2024-01-20"),
            ("B", "2024-01-01", "2024-01-20"),
        ]
        assert ds.metadata.characteristics["date_pinned"] is True


class TestFredFrequency:
    """A frequency outside ``D``, ``W``, ``M`` is refused, with or without fredapi."""

    def test_unknown_frequency_was_read_as_daily(self, fred: dict[str, Any]) -> None:
        """Before, ``"Q"`` returned the daily observations, labelled ``"Q"``."""
        fred.update(A=_daily(1, 20))

        with pytest.raises(ValueError, match="frequency must be one of 'D', 'W', 'M'; got 'Q'"):
            load_fred_rates("A", frequency="Q", api_key="k")  # type: ignore[arg-type]

        assert FakeFred.requests == []  # refused before any request

    def test_refused_before_fredapi_is_imported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(sys.modules, "fredapi", None)  # "import fredapi" raises ImportError

        with pytest.raises(ValueError, match="frequency must be one of"):
            load_fred_rates("A", frequency="weekly", api_key="k")  # type: ignore[arg-type]
        with pytest.raises(ImportError, match="fredapi required"):
            load_fred_rates("A", frequency="W", api_key="k")


# =============================================================================
# M3 and M4
# =============================================================================

# datasetsforecast 1.1.0: M3Info and M4Info are built from classes with these names.
UPSTREAM_M3_GROUPS = ("Yearly", "Quarterly", "Monthly", "Other")
UPSTREAM_M4_GROUPS = ("Yearly", "Quarterly", "Monthly", "Weekly", "Daily", "Hourly", "Other")

# The forecast horizon datasetsforecast 1.1.0 records for each M3 group (``m3.py``, the
# ``horizon`` field of its Yearly, Quarterly, Monthly and Other classes).
UPSTREAM_M3_HORIZON = {"yearly": 6, "quarterly": 8, "monthly": 18, "other": 8}


def _frame(lengths: dict[str, int]) -> pd.DataFrame:
    """The frame upstream returns: series ``i`` (from 1) has the values ``1000 i + t``."""
    rows = []
    for i, (unique_id, length) in enumerate(lengths.items(), start=1):
        for t, day in enumerate(pd.date_range("1990-01-31", periods=length, freq="D")):
            rows.append({"unique_id": unique_id, "ds": day, "y": 1000.0 * i + t})
    return pd.DataFrame(rows).sort_values(["unique_id", "ds"]).reset_index(drop=True)


class FakeLoader:
    """Stands in for ``datasetsforecast.m3.M3`` or ``.m4.M4``: a case-sensitive group lookup."""

    def __init__(self, groups: tuple[str, ...]) -> None:
        self.groups = groups
        self.frame: pd.DataFrame = _frame({"A1": 40, "A2": 40, "A3": 40})
        self.calls: list[tuple[str, str]] = []

    def load(self, directory: str, group: str) -> tuple[pd.DataFrame, None, None]:
        if group not in self.groups:
            raise Exception(f"Unknown group {group}")  # noqa: TRY002 - upstream's own type
        self.calls.append((directory, group))
        return self.frame, None, None


@pytest.fixture
def monash(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> dict[str, FakeLoader]:
    """Install the stand-in ``datasetsforecast`` and keep its cache directory in ``tmp_path``."""
    loaders = {"M3": FakeLoader(UPSTREAM_M3_GROUPS), "M4": FakeLoader(UPSTREAM_M4_GROUPS)}
    package = types.ModuleType("datasetsforecast")
    m3 = types.ModuleType("datasetsforecast.m3")
    m4 = types.ModuleType("datasetsforecast.m4")
    m3.M3 = loaders["M3"]  # type: ignore[attr-defined]
    m4.M4 = loaders["M4"]  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "datasetsforecast", package)
    monkeypatch.setitem(sys.modules, "datasetsforecast.m3", m3)
    monkeypatch.setitem(sys.modules, "datasetsforecast.m4", m4)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    return loaders


class TestM3:
    """Every subset reaches datasetsforecast under the name it knows."""

    @pytest.mark.parametrize("subset", ["yearly", "quarterly", "monthly", "other"])
    def test_every_subset_loads(
        self, monash: dict[str, FakeLoader], tmp_path: Path, subset: Any
    ) -> None:
        """Before, each of the four raised ``Exception: Unknown group <subset>``."""
        horizon = UPSTREAM_M3_HORIZON[subset]

        ds = load_m3(subset=subset)
        train, test = ds.get_train_test_split()

        assert monash["M3"].calls == [(str(tmp_path / "datasetsforecast"), subset.capitalize())]
        assert ds.values.shape == (3, 40)
        for row in range(3):
            np.testing.assert_array_equal(ds.values[row], 1000.0 * (row + 1) + np.arange(40))
        assert ds.metadata.name == f"m3_{subset}"
        assert ds.metadata.horizon == horizon
        assert ds.metadata.train_end_idx == 40 - horizon
        assert test.shape == (3, horizon)  # the last `horizon` observations of each series
        np.testing.assert_array_equal(test[0], 1000.0 + np.arange(40 - horizon, 40))
        assert train.shape == (3, 40 - horizon)
        assert ds.metadata.official_split is True
        assert ds.metadata.truncated is False

    def test_series_of_unequal_length_are_cut_to_the_shortest_and_flagged(
        self, monash: dict[str, FakeLoader]
    ) -> None:
        monash["M3"].frame = _frame({"M1": 40, "M2": 50})

        ds = load_m3(subset="yearly")

        assert ds.values.shape == (2, 40)
        np.testing.assert_array_equal(ds.values[1], 2000.0 + np.arange(40))  # its first 40
        assert ds.metadata.truncated is True
        assert ds.metadata.official_split is False
        assert ds.metadata.original_series_lengths == [40, 50]

    def test_sample_size_keeps_that_many_whole_series(self, monash: dict[str, FakeLoader]) -> None:
        monash["M3"].frame = _frame({f"M{i}": 40 for i in range(1, 6)})
        source = {tuple(1000.0 * i + np.arange(40)) for i in range(1, 6)}

        ds = load_m3(subset="yearly", sample_size=2)

        assert ds.values.shape == (2, 40)
        assert {tuple(row) for row in ds.values} <= source
        assert len({tuple(row) for row in ds.values}) == 2

    def test_unknown_subset_is_refused_by_name(self, monash: dict[str, FakeLoader]) -> None:
        with pytest.raises(ValueError, match="subset must be one of 'yearly'") as excinfo:
            load_m3(subset="Monthly")  # type: ignore[arg-type]

        assert "'other'; got 'Monthly'" in str(excinfo.value)
        assert monash["M3"].calls == []


class TestM4:
    """``load_m4`` already capitalised its subset; its option check is new."""

    def test_group_name_is_still_capitalised(self, monash: dict[str, FakeLoader]) -> None:
        ds = load_m4(subset="weekly")

        assert [group for _, group in monash["M4"].calls] == ["Weekly"]
        assert (ds.metadata.name, ds.metadata.horizon) == ("m4_weekly", 13)

    def test_unknown_subset_is_refused_by_name(self, monash: dict[str, FakeLoader]) -> None:
        """datasetsforecast has an M4 group ``'Other'``, which this loader does not offer.

        Before, ``"other"`` was downloaded and the loader then failed with ``KeyError: 'other'``.
        """
        with pytest.raises(ValueError, match="subset must be one of 'yearly'") as excinfo:
            load_m4(subset="other")  # type: ignore[arg-type]

        assert "'hourly'; got 'other'" in str(excinfo.value)
        assert monash["M4"].calls == []


@pytest.mark.parametrize("load", [load_m3, load_m4])
def test_subset_is_refused_before_datasetsforecast_is_imported(
    load: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(sys.modules, "datasetsforecast", None)
    monkeypatch.setitem(sys.modules, "datasetsforecast.m3", None)

    with pytest.raises(ValueError, match="subset must be one of"):
        load(subset="decennial")
    with pytest.raises(ImportError, match="datasetsforecast required"):
        load(subset="monthly")

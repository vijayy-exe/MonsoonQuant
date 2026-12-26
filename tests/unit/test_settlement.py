from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest

from mq.index.settlement import season_deviations, settlement_view
from mq.specs.contract import ContractSpec
from mq.specs.loader import load_contract_spec


@pytest.fixture(scope="module")
def spec() -> ContractSpec:
    return load_contract_spec(Path("specs/contracts/RAINCHNNAI/2026-08-31.yaml"))


@pytest.fixture(scope="module")
def daily() -> pl.DataFrame:
    """Made-up rain for every day from 1971 to 10 Oct 2026."""
    rng = np.random.default_rng(11)
    start, end = date(1971, 1, 1), date(2026, 10, 10)
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    return pl.DataFrame({"date": days, "rain_mm": rng.gamma(0.4, 20.0, size=len(days))})


def test_index_starts_at_the_published_season_total(spec, daily) -> None:  # type: ignore[no-untyped-def]
    view = settlement_view(spec, daily, as_of=date(2026, 8, 31), expiry=date(2026, 10, 31))
    assert view.anchor == 998.25
    assert view.index_now == pytest.approx(998.25)


def test_later_months_are_more_uncertain(spec, daily) -> None:  # type: ignore[no-untyped-def]
    sds = [
        float(np.std(settlement_view(spec, daily, as_of=date(2026, 9, 1), expiry=e).values))
        for e in (date(2026, 10, 31), date(2026, 12, 1), date(2027, 1, 1))
    ]
    assert sds[0] < sds[1] < sds[2]


def test_the_last_month_settles_at_season_rain_plus_a_constant(spec, daily) -> None:  # type: ignore[no-untyped-def]
    view = settlement_view(spec, daily, as_of=date(2025, 8, 31), expiry=date(2026, 1, 1))
    dev = season_deviations(spec, daily.filter(pl.col("date") <= date(2025, 8, 31)))
    totals = dev.group_by("year").agg(pl.col("rain_mm").sum()).sort("year")["rain_mm"].to_numpy()
    gap = view.values - totals
    np.testing.assert_allclose(gap, gap[0])


def test_nothing_after_the_valuation_day_is_used(spec, daily) -> None:  # type: ignore[no-untyped-def]
    as_of = date(2026, 9, 15)
    changed = daily.with_columns(
        pl.when(pl.col("date") > as_of).then(9_999.0).otherwise(pl.col("rain_mm")).alias("rain_mm")
    )
    a = settlement_view(spec, daily, as_of=as_of, expiry=date(2026, 12, 1))
    b = settlement_view(spec, changed, as_of=as_of, expiry=date(2026, 12, 1))
    np.testing.assert_array_equal(a.values, b.values)
    assert a.index_now == b.index_now


def test_a_settled_month_has_no_uncertainty_left(spec, daily) -> None:  # type: ignore[no-untyped-def]
    view = settlement_view(spec, daily, as_of=date(2025, 11, 20), expiry=date(2025, 10, 31))
    at_expiry = settlement_view(spec, daily, as_of=date(2025, 10, 31), expiry=date(2025, 10, 31))
    assert np.ptp(view.values) == 0
    assert view.index_now == pytest.approx(at_expiry.index_now, rel=5e-2)

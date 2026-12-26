"""What a listed month settles at, and what it could still settle at.

Every month of a season tracks the same index, but each settles on its own day.
On that day the index reads

    A + sum over the days so far of (rain - normal rain for that day)

where A is the exchange's published season total. Two things follow, and the
project missed both until 26 Dec 2026.

1. **The months are different bets.** October settles with two months of rain
   still to come, so it is much less uncertain than December. They used to be
   given the same value and the same band.
2. **At the end of the season the normals cancel.** They add up to A, so the last
   month settles at the season's total rain, give or take the gap between A and
   this project's own estimate of the normal.

The index starts at the exchange's A, not at the total of the gridded normals,
which is 8% lower for Chennai. Deviations still come from the IMD grid, because
the exchange's station record is not public. That gap is a known limit.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import polars as pl

from mq.specs.contract import ContractSpec, LPARef, MonthDay


@dataclass(frozen=True)
class SettlementView:
    """The settlement of one listed month as seen on one day."""

    as_of: date
    expiry: date
    anchor: float
    index_now: float
    years: list[int]
    values: np.ndarray  # one possible settlement per past season

    @property
    def fair_value(self) -> float:
        return float(np.mean(self.values))

    @property
    def standard_error(self) -> float:
        return float(np.std(self.values, ddof=1) / np.sqrt(len(self.values)))

    def quantile(self, q: float) -> float:
        return float(np.quantile(self.values, q))


def _key(month: int, day: int) -> int:
    return month * 100 + day


def season_deviations(spec: ContractSpec, daily: pl.DataFrame) -> pl.DataFrame:
    """Columns year, key (month * 100 + day), rain_mm, normal_mm, deviation_mm for
    every season day. `daily` is the station average series: date, rain_mm."""
    if not (
        isinstance(spec.index.period_start, MonthDay)
        and isinstance(spec.index.period_end, MonthDay)
        and isinstance(spec.index.lpa, LPARef)
    ):
        raise ValueError(f"{spec.contract_code}: the contract spec is still a draft")
    start = _key(spec.index.period_start.month, spec.index.period_start.day)
    end = _key(spec.index.period_end.month, spec.index.period_end.day)
    # month and day come back as 8 bit integers, which overflow at 128
    key = pl.col("date").dt.month().cast(pl.Int32) * 100 + pl.col("date").dt.day().cast(pl.Int32)
    season = (
        daily.with_columns(key.alias("key"), pl.col("date").dt.year().alias("year"))
        .filter(pl.col("key").is_between(start, end))
        .select("year", "key", "date", "rain_mm")
    )
    lpa = spec.index.lpa
    normals = (
        season.filter(
            pl.col("year").is_between(lpa.base_period_start_year, lpa.base_period_end_year)
        )
        .group_by("key")
        .agg(pl.col("rain_mm").mean().alias("normal_mm"))
    )
    if normals.is_empty():
        raise ValueError(f"{spec.contract_code}: no rain in the base period for the normals")
    return (
        season.join(normals, on="key")
        .with_columns((pl.col("rain_mm") - pl.col("normal_mm")).alias("deviation_mm"))
        .sort("year", "key")
    )


def season_anchor(spec: ContractSpec, deviations: pl.DataFrame) -> float:
    """The exchange's published season total, or the gridded one if it has none."""
    if isinstance(spec.index.lpa, LPARef) and spec.index.lpa.season_total_mm is not None:
        return spec.index.lpa.season_total_mm
    return float(deviations.unique(subset="key")["normal_mm"].sum())


def settlement_view(
    spec: ContractSpec, daily: pl.DataFrame, *, as_of: date, expiry: date
) -> SettlementView:
    """The index on `as_of`, and where each past season's remaining weather would
    take it by `expiry`.

    Only seasons before `as_of`'s own are used, and `as_of` itself counts as
    observed. A season with a missing day in the window is left out."""
    if expiry.year != as_of.year:
        # A month due on 1 January settles on the last day of the season.
        expiry = date(as_of.year, 12, 31)
    if not isinstance(spec.index.period_end, MonthDay):
        raise ValueError(f"{spec.contract_code}: the contract spec is still a draft")
    season_end = date(as_of.year, spec.index.period_end.month, spec.index.period_end.day)
    expiry = min(expiry, season_end)
    dev = season_deviations(spec, daily.filter(pl.col("date") <= as_of))
    anchor = season_anchor(spec, dev)

    today, last = _key(as_of.month, as_of.day), _key(expiry.month, expiry.day)
    this_season = dev.filter((pl.col("year") == as_of.year) & (pl.col("key") <= min(today, last)))
    index_now = anchor + float(this_season["deviation_mm"].sum())

    past = dev.filter(pl.col("year") < as_of.year)
    window = past.filter((pl.col("key") > today) & (pl.col("key") <= last))
    if window.is_empty():  # already settled
        years = sorted(past["year"].unique().to_list())
        return SettlementView(
            as_of, expiry, anchor, index_now, years, np.full(max(len(years), 1), index_now)
        )
    per_year = window.group_by("year").agg(pl.col("deviation_mm").sum(), pl.len()).sort("year")
    per_year = per_year.filter(pl.col("len") == window["key"].n_unique())
    values = index_now + per_year["deviation_mm"].to_numpy()
    return SettlementView(as_of, expiry, anchor, index_now, per_year["year"].to_list(), values)

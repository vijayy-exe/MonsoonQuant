"""Shared helpers for API routes that need a real resolved contract
spec plus real IMD rain-grid data -- the `basis`, `hedge`, and
`parametric/design` endpoints all start from exactly this (load spec,
load rain grid, build the real official index), so it's factored out
once here rather than copy-pasted per route (which is how the original
`.scratch/*_demo.py` scripts each did it, fine for one-off scripts, not
for routes that need to stay consistent)."""

from __future__ import annotations

from datetime import date

import polars as pl
from sqlalchemy import select
from sqlalchemy.orm import Session

from mq.api.errors import unknown_series
from mq.db.models import ContractSpecRow
from mq.forecasting.features import station_average_daily_series
from mq.index.lpa import DailyLPA, compute_daily_lpa
from mq.io.asof import read_as_of
from mq.pipelines.climate_idx import PARQUET_DIR as CLIMATE_IDX_PARQUET_DIR
from mq.pipelines.imd import PARQUET_DIR, REALTIME_PARQUET_DIR
from mq.pricing.burn import build_burn_sample
from mq.pricing.simulator_glm import ChainModel, attach_monthly_covariate, fit_chain_model
from mq.pricing.simulator_ref import SimRequest, calibrate_overdispersion_sd
from mq.specs.contract import ContractSpec, LPARef, MonthDay
from mq.specs.loader import is_draft

# LPA base period used throughout this project (M3's real CDR index,
# M11's real scenario-lab run) -- not a new constant for the API layer.

# Every season in the IMD archive, without gaps. Until 26 Dec 2026 this was
# 1991-2020 plus 2023, 31 seasons.
BASIS_YEARS = [*range(1951, 2026)]

# Only the parts of India the contracts are about: half a degree more than the
# widest basis grid the API offers around each pair of stations. The full grid is
# 137 million rows and does not fit in memory on a laptop.
REGIONS: list[tuple[float, float, float, float]] = [
    (11.5, 14.6, 78.6, 81.8),  # Chennai: lat, lat, lon, lon
    (17.4, 20.6, 71.3, 74.4),  # Mumbai
]


def load_resolved_spec(db: Session, series_id: str, contract_code: str) -> ContractSpec:
    """The real, most-recent resolved `ContractSpec` for `contract_code`,
    reconstructed directly from the `contract_specs` table's stored JSON
    (the same shape `register_contract_spec` wrote it in) -- no
    filesystem YAML read needed at request time."""
    spec_row = db.execute(
        select(ContractSpecRow)
        .where(ContractSpecRow.contract_code == contract_code)
        .order_by(ContractSpecRow.spec_version.desc())
        .limit(1)
    ).scalar_one_or_none()
    if spec_row is None:
        raise unknown_series(f"{series_id}: no contract spec registered for {contract_code}")
    spec = ContractSpec.model_validate(spec_row.yaml)
    if is_draft(spec):
        raise unknown_series(
            f"{series_id}: contract spec is still a draft (unresolved VERIFY items)"
        )
    return spec


def _in_regions(extra: tuple[float, float] | None) -> pl.Expr:
    boxes = list(REGIONS)
    if extra is not None:
        lat, lon = extra
        boxes.append((lat - 0.6, lat + 0.6, lon - 0.6, lon + 0.6))
    return pl.any_horizontal(
        [
            pl.col("lat").is_between(la0, la1) & pl.col("lon").is_between(lo0, lo1)
            for la0, la1, lo0, lo1 in boxes
        ]
    )


def _scan_historical(extra: tuple[float, float] | None = None) -> pl.DataFrame:
    """The filters run inside the parquet scan, so rows outside the regions are
    never held in memory."""
    return (
        pl.scan_parquet(f"{PARQUET_DIR}/**/*.parquet", hive_partitioning=True)
        .filter(pl.col("year").is_in(BASIS_YEARS) & _in_regions(extra))
        .collect()
    )


def load_rain_grid(as_of: date, *, near: tuple[float, float] | None = None) -> pl.DataFrame:
    """IMD rain around both contracts' stations for every complete season, never
    past `as_of`. `near` adds the area around one more (lat, lon), for a location
    outside those regions."""
    return read_as_of(loader=lambda: _scan_historical(near), date_col="date", as_of=as_of)


_RAIN_GRID_COLS = ["date", "lat", "lon", "rain_mm"]


def load_combined_rain_grid(as_of: date) -> pl.DataFrame:
    """`load_rain_grid` plus the near real time feed, for the season in progress.

    The feed holds a few exact repeats of the same day, which are dropped. Its
    dates never overlap the archive, and that is checked."""
    historical = load_rain_grid(as_of)
    realtime = read_as_of(
        loader=lambda: (
            pl.scan_parquet(f"{REALTIME_PARQUET_DIR}/**/*.parquet", hive_partitioning=True)
            .filter(_in_regions(None))
            .collect()
        ),
        date_col="date",
        as_of=as_of,
    ).unique(subset=_RAIN_GRID_COLS, keep="first")

    if historical.height > 0 and realtime.height > 0:
        latest, earliest = str(historical["date"].max()), str(realtime["date"].min())
        if latest >= earliest:
            raise ValueError(f"the archive (to {latest}) and the feed (from {earliest}) overlap")
    return pl.concat([historical.select(_RAIN_GRID_COLS), realtime.select(_RAIN_GRID_COLS)]).sort(
        "date"
    )


def official_index_values(spec: ContractSpec, rain_grid: pl.DataFrame) -> dict[int, float]:
    """The real official (2-station) index value per season, M4's own
    `build_burn_sample` reconstruction -- the hedging/cover instrument
    every risk-engine route prices or optimises against."""
    sample = build_burn_sample(spec, rain_grid, BASIS_YEARS)
    return dict(zip(sample.years, sample.payoffs, strict=True))


def load_climate_idx(as_of: date) -> pl.DataFrame:
    """The real ONI/DMI series (`mq.pipelines.climate_idx`), bounded by
    the as_of-aware `mq.io` layer -- the chain model's two real
    covariates (M5.1/M5.2)."""
    return read_as_of(
        loader=lambda: pl.read_parquet(
            f"{CLIMATE_IDX_PARQUET_DIR}/**/*.parquet", hive_partitioning=True
        ),
        date_col="date",
        as_of=as_of,
    )


def fit_real_chain_model(
    spec: ContractSpec, rain_grid: pl.DataFrame, climate_idx: pl.DataFrame
) -> tuple[ChainModel, DailyLPA, float, float]:
    """The real M5.1/M5.2 chain-model fit (`fit_chain_model`), on the
    real station-averaged daily rainfall + real ONI/DMI covariates --
    the same pipeline `.scratch/scenarios_demo.py`/`greeks_demo.py` each
    ran ad hoc, factored out once here so routes don't re-derive it.
    `fit_chain_model` itself is fast (~0.1s, confirmed by timing it
    directly); the real cost is the daily-series prep (~7s, dominated by
    the monthly-covariate join) -- see the `scenarios`/`greeks` routes'
    own model-fit cache for why that cost is paid once per
    (contract_code, as_of), not once per request.

    Returns `(model, daily_lpa, mean_oni, mean_dmi)` -- the fitted model,
    the real climatological daily-LPA baseline (needed by every
    simulate/Greeks call), and the real covariates' own historical means
    (a defensible default baseline state when a caller doesn't override
    oni/dmi for a specific scenario)."""
    if not isinstance(spec.stations, list):
        raise ValueError(f"{spec.contract_code}: contract spec has no resolved stations")
    avg_series = station_average_daily_series(rain_grid, spec.stations)
    daily = attach_monthly_covariate(avg_series, climate_idx, index_name="oni", col_name="oni")
    daily = attach_monthly_covariate(daily, climate_idx, index_name="dmi", col_name="dmi")
    model = fit_chain_model(daily, n_harmonics=3, covariate_cols=["oni", "dmi"])

    # compute_daily_lpa looks up the nearest grid cell to (lat, lon) --
    # the station-averaged series isn't gridded, so it's given a single
    # synthetic (lat=0, lon=0) cell to make the lookup trivially match,
    # the same trick `.scratch/scenarios_demo.py` used.
    lpa = spec.index.lpa
    if not isinstance(lpa, LPARef):
        raise ValueError(f"{spec.contract_code}: the contract spec is still a draft")
    avg_grid = avg_series.with_columns(lat=pl.lit(0.0), lon=pl.lit(0.0))
    daily_lpa = compute_daily_lpa(
        avg_grid,
        lat=0.0,
        lon=0.0,
        base_period_start_year=lpa.base_period_start_year,
        base_period_end_year=lpa.base_period_end_year,
    )
    mean_oni = float(daily.select(pl.col("oni").mean()).item())
    mean_dmi = float(daily.select(pl.col("dmi").mean()).item())
    return model, daily_lpa, mean_oni, mean_dmi


def season_spread(
    spec: ContractSpec, model: ChainModel, daily_lpa: DailyLPA, covariates: list[float], sd: float
) -> float:
    """How much whole seasons must differ, beyond day to day chance, for simulated
    season totals to vary as much as real ones (`sd`).

    Calibrated over the whole season. It used to be a 91 day window starting the
    day after the request, compared with the spread of whole seasons."""
    start, end = spec.index.period_start, spec.index.period_end
    if not (isinstance(start, MonthDay) and isinstance(end, MonthDay)):
        raise ValueError(f"{spec.contract_code}: the contract spec is still a draft")
    first, last = date(2025, start.month, start.day), date(2025, end.month, end.day)
    template = SimRequest(
        n_paths=4000,
        start_date=first,
        n_days=(last - first).days + 1,
        seed=42,
        observed_to_date=0.0,
        start_state=0,
        covariates=covariates,
    )
    return calibrate_overdispersion_sd(model, daily_lpa, template, target_seasonal_total_sd=sd)

"""The forecasting contest: every model, run the same way over the same seasons.

`clim_baseline` is the one to beat. It says the rest of this season will look like
the same calendar days in every earlier season, and nothing else.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from multiprocessing import get_context
from typing import Any

import numpy as np
import polars as pl

from mq.forecasting.analog import analog_forecast
from mq.forecasting.climatology import enso_conditioned_remaining_rain_forecast
from mq.forecasting.conformal import cqr_forecast_samples, fit_cqr_quantile_model
from mq.forecasting.evaluate import (
    BacktestResult,
    ModelFn,
    climatology_baseline_forecast,
    walk_forward_backtest,
)
from mq.forecasting.lgbm_quantile import (
    FEATURE_COLS,
    fit_lgbm_quantile_model,
    lgbm_forecast_samples,
)

BASELINE = "clim_baseline"
MIN_TRAIN_YEARS = 10

# Fixed on 26 Dec 2026, before this model was scored on anything, and not tuned
# since: one standard deviation of each driver.
SOFT_BANDWIDTH = 1.0


def soft_enso_iod_forecast(table: pl.DataFrame, target_year: int, issue_date: date) -> np.ndarray:
    """Every earlier season counts, but those whose Pacific (ONI) and Indian Ocean
    (DMI) looked like this one's count for more. Returns 200 evenly spaced
    quantiles of the weighted sample."""
    day = table.filter(
        (pl.col("issue_month") == issue_date.month) & (pl.col("issue_day") == issue_date.day)
    ).drop_nulls(["oni", "dmi"])
    past, now = day.filter(pl.col("year") != target_year), day.filter(pl.col("year") == target_year)
    if past.height < 5 or now.height == 0:
        raise ValueError("not enough seasons with both ocean indices")
    drivers = past.select("oni", "dmi").to_numpy()
    scale = drivers.std(axis=0, ddof=1)
    distance = (drivers - now.select("oni", "dmi").to_numpy()[0]) / np.where(scale > 0, scale, 1.0)
    weight = np.exp(-0.5 * (distance**2).sum(axis=1) / SOFT_BANDWIDTH**2)
    values = past["target_remaining_rain_mm"].to_numpy()
    order = np.argsort(values)
    cumulative = np.cumsum(weight[order])
    if cumulative[-1] <= 0:
        raise ValueError("no earlier season is anywhere near this one")
    at = (cumulative - 0.5 * weight[order]) / cumulative[-1]
    return np.asarray(np.interp((np.arange(200) + 0.5) / 200, at, values[order]))


def _enso(table: pl.DataFrame, target_year: int, issue_date: date) -> np.ndarray:
    forecast = enso_conditioned_remaining_rain_forecast(
        table, target_year=target_year, issue_date=issue_date
    )
    return np.array(forecast.sample_values)


def _analog(table: pl.DataFrame, target_year: int, issue_date: date) -> np.ndarray:
    forecast = analog_forecast(table, target_year=target_year, issue_date=issue_date, k=5)
    return np.array(forecast.sample_values)


def _fitted(
    fit: Callable[[pl.DataFrame, int], Any],
    sample: Callable[[Any, np.ndarray, np.random.Generator], np.ndarray],
    seed: int,
) -> ModelFn:
    """A model fitted once per test season, on the seasons before it."""
    fitted: dict[int, Any] = {}
    rng = np.random.default_rng(seed)

    def forecast(table: pl.DataFrame, target_year: int, issue_date: date) -> np.ndarray:
        target = table.filter(pl.col("year") == target_year)
        if target.height == 0:
            raise ValueError("nothing to forecast")
        if target_year not in fitted:
            fitted.clear()  # only the current season's model is needed
            fitted[target_year] = fit(table.filter(pl.col("year") != target_year), target_year)
        return sample(fitted[target_year], target.select(FEATURE_COLS).to_numpy()[0], rng)

    return forecast


def models() -> dict[str, ModelFn]:
    """A fresh set, simplest first."""
    return {
        BASELINE: climatology_baseline_forecast,
        "soft_enso_iod_v1": soft_enso_iod_forecast,
        "enso_clim_v1": _enso,
        "analog_v1": _analog,
        "lgbm_q_v1": _fitted(
            lambda rows, _year: fit_lgbm_quantile_model(rows),
            lambda m, x, rng: lgbm_forecast_samples(m, x, rng=rng, n_samples=500),
            seed=10,
        ),
        "lgbm_q_cqr_v1": _fitted(
            lambda rows, year: fit_cqr_quantile_model(rows, seed=year),
            lambda m, x, rng: cqr_forecast_samples(m, x, rng=rng, n_samples=500),
            seed=11,
        ),
    }


def run_model(rows: pl.DataFrame, model_id: str) -> BacktestResult:
    return walk_forward_backtest(
        rows, models()[model_id], model_id=model_id, min_train_years=MIN_TRAIN_YEARS
    )


def run_ladder(rows: pl.DataFrame, *, workers: int = 1) -> list[BacktestResult]:
    """Every model, simplest first. The models do not depend on each other, so
    `workers` changes the time taken and nothing else."""
    ids = list(models())
    if workers == 1:
        return [run_model(rows, model_id) for model_id in ids]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        return list(pool.map(run_model, [rows] * len(ids), ids))

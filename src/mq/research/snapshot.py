"""`mq research snapshot`: everything the public site shows, in one JSON file.

The site has no server. It reads this file, so every number on it comes from the
engines in this package, and anyone can regenerate it.

Only derived results go in: season totals at named places, index levels, prices,
fit parameters and scores. The IMD rainfall grids stay out, because their licence
does not clearly allow passing them on (docs/VERIFY.md, V12).
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from mq.api.common import (
    BASIS_YEARS,
    REGIONS,
    fit_real_chain_model,
    load_climate_idx,
    load_combined_rain_grid,
    season_spread,
)
from mq.forecasting.evaluate import BacktestResult, crpss, season_bootstrap_crpss
from mq.forecasting.features import build_training_rows, station_average_daily_series
from mq.forecasting.ladder import BASELINE, MIN_TRAIN_YEARS, run_ladder
from mq.index.settlement import season_anchor, season_deviations, settlement_view
from mq.io.grid import nearest_cell
from mq.ledger.hashing import canonical_json
from mq.ledger.verify import NOT_HASHED, verify_files
from mq.pricing.simulator import simulate
from mq.pricing.simulator_features import build_daily_arrays
from mq.pricing.simulator_ref import SimRequest
from mq.risk.basis import compute_basis_stats
from mq.specs.contract import ContractSpec, MonthDay
from mq.specs.loader import load_contract_spec
from mq.specs.registry import ListedSeries

SPECS = {
    "RAINCHNNAI": Path("specs/contracts/RAINCHNNAI/2026-08-31.yaml"),
    "RAINMUMBAI": Path("specs/contracts/RAINMUMBAI/2026-05-29.yaml"),
}
LISTED = {"RAINCHNNAI": (10, 11, 12), "RAINMUMBAI": (6, 7, 8, 9)}
CITY = {"RAINCHNNAI": "Chennai", "RAINMUMBAI": "Mumbai"}
REGION = dict(zip(SPECS, REGIONS, strict=True))
PLACES: dict[str, list[tuple[str, float, float]]] = {
    "RAINCHNNAI": [
        ("Chennai", 13.07, 80.24),
        ("Tiruvallur", 13.14, 79.91),
        ("Kanchipuram", 12.83, 79.70),
        ("Vellore", 12.92, 79.13),
        ("Puducherry", 11.93, 79.83),
        ("Nellore", 14.44, 79.99),
    ],
    "RAINMUMBAI": [
        ("Mumbai", 19.00, 72.83),
        ("Thane", 19.22, 72.98),
        ("Alibag", 18.64, 72.87),
        ("Pune", 18.52, 73.86),
        ("Nashik", 20.00, 73.79),
        ("Ratnagiri coast", 17.50, 73.20),
    ],
}


def _round(values: Any, digits: int = 1) -> list[float]:
    return [round(float(v), digits) for v in values]


def _season(spec: ContractSpec, year: int) -> tuple[date, date]:
    start, end = spec.index.period_start, spec.index.period_end
    if not (isinstance(start, MonthDay) and isinstance(end, MonthDay)):
        raise ValueError(f"{spec.contract_code}: the contract spec is still a draft")
    return date(year, start.month, start.day), date(year, end.month, end.day)


def _cell_totals(spec: ContractSpec, code: str, grid: pl.DataFrame) -> pl.DataFrame:
    """Season rain per grid cell and year, complete seasons only."""
    la0, la1, lo0, lo1 = REGION[code]
    start, end = _season(spec, 2025)
    key = pl.col("date").dt.month().cast(pl.Int32) * 100 + pl.col("date").dt.day().cast(pl.Int32)
    n_days = (end - start).days + 1
    return (
        grid.filter(
            pl.col("lat").is_between(la0, la1)
            & pl.col("lon").is_between(lo0, lo1)
            & key.is_between(start.month * 100 + start.day, end.month * 100 + end.day)
            & (pl.col("date") < date(2026, 1, 1))
        )
        .group_by("lat", "lon", pl.col("date").dt.year().alias("year"))
        .agg(pl.col("rain_mm").sum().alias("total"), pl.len().alias("days"))
        .filter(pl.col("days") == n_days)
        .sort("lat", "lon", "year")
    )


def contract_snapshot(
    code: str, grid: pl.DataFrame, climate: pl.DataFrame, *, as_of: date
) -> dict[str, Any]:
    spec = load_contract_spec(SPECS[code])
    if not isinstance(spec.stations, list):
        raise ValueError(f"{code}: the contract spec is still a draft")
    daily = station_average_daily_series(grid, spec.stations)
    start, end = _season(spec, as_of.year)
    dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    keys = [d.month * 100 + d.day for d in dates]
    seen = min(as_of, end)

    dev = season_deviations(spec, daily)
    anchor = season_anchor(spec, dev)
    wide = (
        dev.pivot(on="year", index="key", values="deviation_mm")
        .join(pl.DataFrame({"key": keys}), on="key", how="right")
        .sort("key")
    )
    years = [y for y in BASIS_YEARS if str(y) in wide.columns]
    paths = anchor + np.cumsum(wide.select([str(y) for y in years]).to_numpy(), axis=0)
    this_year = anchor + np.cumsum(wide[str(as_of.year)].drop_nulls().to_numpy())

    # What each listed month was worth on every day of the season.
    months = []
    for month in LISTED[code]:
        due = ListedSeries("", as_of.year, month).due_day
        last = min(due, end)
        rows = []
        for d in [start - timedelta(days=1), *dates]:
            if d > min(seen, last):
                break
            v = settlement_view(spec, daily, as_of=d, expiry=due)
            rows.append(_round([v.index_now, v.fair_value, v.quantile(0.05), v.quantile(0.95)]))
        months.append(
            {
                "name": date(as_of.year, month, 1).strftime("%B"),
                "settles_on": last.isoformat(),
                "settled": seen >= last,
                "by_day": rows,
                "past": _round(paths[keys.index(last.month * 100 + last.day)]),
            }
        )

    # The simulator, fitted on history before this season so it cannot have seen it.
    before = grid.filter(pl.col("date") < start)
    model, daily_lpa, oni, dmi = fit_real_chain_model(spec, before, climate)
    totals = (
        dev.filter(pl.col("year").is_in(years))
        .group_by("year")
        .agg(pl.col("rain_mm").sum())
        .sort("year")["rain_mm"]
        .to_numpy()
    )
    spread = season_spread(spec, model, daily_lpa, [oni, dmi], float(np.std(totals, ddof=1)))
    request = SimRequest(
        n_paths=20_000,
        start_date=start,
        n_days=len(dates),
        seed=1,
        observed_to_date=anchor,
        start_state=0,
        covariates=[oni, dmi],
        overdispersion_sd=spread,
    )
    arrays = build_daily_arrays(
        model, daily_lpa, start_date=start, n_days=len(dates), covariates=[oni, dmi]
    )
    simulated = simulate(model, daily_lpa, request).seasonal_total_mm

    # How well the contract tracks rain elsewhere.
    cells = _cell_totals(spec, code, grid)
    index = {y: float(v) for y, v in zip(years, paths[-1], strict=True)}
    basis = []
    for (lat, lon), cell in cells.group_by(["lat", "lon"], maintain_order=True):
        local = dict(zip(cell["year"].to_list(), cell["total"].to_list(), strict=True))
        if len(local) < 60:
            continue
        s = compute_basis_stats(local, index)
        basis.append(
            [
                float(str(lat)),
                float(str(lon)),
                round(s.correlation, 3),
                round(max(0.0, s.hedge_effectiveness), 3),
                round(float(np.mean(list(local.values())))),
            ]
        )
    places = []
    for name, lat, lon in PLACES[code]:
        near = nearest_cell(cells, lat=lat, lon=lon)
        row = cells.filter((pl.col("lat") == near[0]) & (pl.col("lon") == near[1]))
        local = dict(zip(row["year"].to_list(), row["total"].to_list(), strict=True))
        places.append(
            {
                "name": name,
                "lat": lat,
                "lon": lon,
                "season_mm": [round(local[y]) if y in local else None for y in years],
            }
        )

    return {
        "code": code,
        "city": CITY[code],
        "season": [start.isoformat(), end.isoformat()],
        "seen_to": seen.isoformat(),
        "anchor": anchor,
        "multiplier": float(str(spec.multiplier_inr_per_point)),
        "stations": [{"name": s.name, "lat": s.lat, "lon": s.lon} for s in spec.stations],
        "years": years,
        "index": _round(this_year),
        "band": {str(q): _round(np.quantile(paths, q / 100, axis=1)) for q in (5, 25, 50, 75, 95)},
        "past_final": _round(paths[-1]),
        "past_rain": _round(totals),
        "months": months,
        "sim": {
            "p01": _round(arrays.p01, 5),
            "p11": _round(arrays.p11, 5),
            "meanAmt": _round(arrays.mean_amt, 4),
            "lpa": _round(arrays.lpa_mm, 4),
            "shape": model.amount.extra["shape"],
            "overdispersion": spread,
            "check": {
                "real": _round([np.mean(totals), *np.quantile(totals, [0.05, 0.5, 0.95])]),
                "simulated": _round([simulated.mean(), *np.quantile(simulated, [0.05, 0.5, 0.95])]),
            },
        },
        "basis": basis,
        "places": places,
    }


def contest_snapshot(results: list[BacktestResult]) -> dict[str, Any]:
    baseline = next(r for r in results if r.model_id == BASELINE)
    return {
        "test_seasons": len(baseline.crps_by_year),
        "min_train_seasons": MIN_TRAIN_YEARS,
        "forecasts": baseline.n_predictions,
        "models": [
            {
                "id": r.model_id,
                "crps": round(r.mean_crps, 1),
                "skill": None
                if r is baseline
                else round(crpss(r.mean_crps, baseline.mean_crps), 4),
                "skill_90": None
                if r is baseline
                else _round(season_bootstrap_crpss(r, baseline), 4),
                "coverage_90": round(r.coverage_by_level[0.9], 3),
            }
            for r in results
        ],
    }


def ledger_snapshot(grid: pl.DataFrame, *, as_of: date) -> dict[str, Any]:
    """Every published forecast with the exact text that was hashed, so a browser can
    check it, and what has fallen since."""
    report = verify_files()
    if not report.valid:
        raise ValueError(f"the published ledger does not verify: {report.breaks}")
    rows = []
    for path in sorted(Path("ledger").glob("*/*/*.jsonl")):
        for line in path.read_text().splitlines():
            row = json.loads(line)
            spec = load_contract_spec(SPECS[row["contract_code"]])
            if not isinstance(spec.stations, list):
                raise ValueError("draft spec")
            daily = station_average_daily_series(grid, spec.stations)
            issued = date.fromisoformat(row["as_of_date"])
            _, end = _season(spec, issued.year)
            fallen = daily.filter((pl.col("date") > issued) & (pl.col("date") <= min(as_of, end)))[
                "rain_mm"
            ].sum()
            rows.append(
                {
                    "text": canonical_json({k: v for k, v in row.items() if k not in NOT_HASHED}),
                    "payload_sha256": row["payload_sha256"],
                    "prev_hash": row["prev_hash"],
                    "row_hash": row["row_hash"],
                    "id": row["id"],
                    "model": row["model_id"],
                    "version": row["model_version"],
                    "issued": row["issued_at"][:10],
                    "from": row["as_of_date"],
                    "q": {k: round(v, 1) for k, v in row["quantiles"].items()},
                    "fallen_since": round(float(fallen), 1),
                }
            )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def build_snapshot(as_of: date) -> dict[str, Any]:
    grid = load_combined_rain_grid(as_of)
    climate = load_climate_idx(as_of)
    latest = grid["date"].max()
    if not isinstance(latest, date):
        raise ValueError("no rain data")
    as_of = min(as_of, latest)
    rows = build_training_rows(load_contract_spec(SPECS["RAINCHNNAI"]), grid, climate, BASIS_YEARS)
    return {
        "as_of": as_of.isoformat(),
        "contracts": {code: contract_snapshot(code, grid, climate, as_of=as_of) for code in SPECS},
        "contest": contest_snapshot(run_ladder(rows, workers=3)),
        "ledger": ledger_snapshot(grid, as_of=as_of),
    }


def write_snapshot(as_of: date, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build_snapshot(as_of), separators=(",", ":")) + "\n")
    return out

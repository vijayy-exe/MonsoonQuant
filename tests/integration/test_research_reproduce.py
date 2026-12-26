"""Real integration test for `mq research reproduce` (SPEC §17
Principle 10, M15) -- runs the actual figure-regeneration pipeline
against real local data and checks the real, measured numbers it
reports match the ones `docs/methods/*.md` and `docs/STATUS.md` cite,
not just that it doesn't crash."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mq.research.reproduce import reproduce_all
from mq.specs.specs_cli import seed_registry


@pytest.fixture(scope="module")
def figures(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    # test_registry_write.py's own teardown DELETEs RAINCHNNAI's
    # registration as part of exercising that same code path; within a
    # single `make check` pytest run this file sorts after it
    # alphabetically, so re-seed defensively rather than depend on
    # cross-file ordering.
    seed_registry()
    out_dir = tmp_path_factory.mktemp("figures")
    return reproduce_all(out_dir)


def _load(figures: dict[str, Path], name: str) -> dict:
    return json.loads(figures[name].read_text())


@pytest.mark.needs_data
def test_burn_distribution_matches_the_real_documented_numbers(figures: dict[str, Path]) -> None:
    data = _load(figures, "burn_distribution")
    assert data["burn"]["n"] == 75
    assert data["burn"]["mean"] == pytest.approx(974.5, abs=0.5)
    assert data["burn"]["median"] == pytest.approx(934.2, abs=0.5)
    # A fit that collapses (gamma's did) scores far from the rest.
    scores = {k: v["mean_crps"] for k, v in data["distribution_selection"].items()}
    assert max(scores.values()) < 1.1 * min(scores.values())


@pytest.mark.needs_data
def test_forecasting_backtest_matches_the_real_documented_numbers(figures: dict[str, Path]) -> None:
    data = _load(figures, "forecasting_backtest")
    assert (data["n_training_years"], data["n_test_years"]) == (75, 65)
    rungs = data["rungs"]
    assert rungs["clim_baseline"]["mean_crps"] == pytest.approx(129.95, abs=0.5)
    # No model beats the plain average: each one's whole 90% range is below zero.
    for model_id in set(rungs) - {"clim_baseline"}:
        assert rungs[model_id]["crpss_90"][1] < 0


@pytest.mark.needs_data
def test_hedge_case_study_buys_a_finite_number_of_lots(figures: dict[str, Path]) -> None:
    """The exposure loses money in wet seasons, so both hedges buy. Until 26 December 2026
    this test expected a short at the position limit, which was a bug (docs/CORRECTIONS.md)."""
    data = _load(figures, "hedge_case_study")
    limit = data["min_variance"]["constraints"]["max_order_lots"]
    for lots in (data["min_variance"]["lots"], data["cvar95"]["lots"]):
        assert 0 < lots < limit
    assert data["cvar95"]["cvar_95"] < data["cvar95"]["do_nothing_cvar_95"]


@pytest.mark.needs_data
def test_parametric_case_study_reproduces_the_optimization_outcome(
    figures: dict[str, Path],
) -> None:
    data = _load(figures, "parametric_case_study")
    opt = data["optimized"]
    assert opt["trigger"] == pytest.approx(934.2, abs=0.5)
    assert opt["premium"] == pytest.approx(168.1, abs=1.0)
    assert opt["basis_failure_probability"] < data["no_cover_basis_failure_probability"]
    assert opt["converged"] is True


@pytest.mark.needs_data
def test_basis_grid_matches_the_real_cell_count(figures: dict[str, Path]) -> None:
    data = _load(figures, "basis_grid")
    assert data["n_cells"] == 12
    correlations = [f["properties"]["correlation"] for f in data["geojson"]["features"]]
    assert max(correlations) >= 0.9  # real stations' own nearest cells

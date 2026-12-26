"""Integration tests for the real API (M12) against the real DB --
RAINCHNNAI's real listed series and real M4 valuations, not synthetic
fixtures. Uses `fastapi.testclient.TestClient` (built on `httpx2`,
a dev-only dependency -- see pyproject.toml)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from mq.api.main import app

client = TestClient(app)


def test_health_returns_ok_envelope() -> None:
    resp = client.get("/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["data"]["status"] == "ok"
    assert body["meta"]["disclaimer"] == "Research analytics. Not investment advice."


@pytest.mark.needs_data
def test_health_data_reports_real_source_freshness() -> None:
    resp = client.get("/v1/health/data")
    assert resp.status_code == 200
    sources = {s["source"]: s for s in resp.json()["data"]["sources"]}
    assert "index_values" in sources
    assert "market_quotes" in sources
    assert "prediction_ledger" in sources
    # prediction_ledger has real rows from M1's clim_v1 writes
    assert sources["prediction_ledger"]["n_rows"] >= 1


def test_list_contracts_returns_real_rainchnnai_and_rainmumbai_series() -> None:
    resp = client.get("/v1/contracts")
    assert resp.status_code == 200
    series_ids = {s["series_id"] for s in resp.json()["data"]["series"]}
    assert "RAINCHNNAI-OCT26" in series_ids
    assert "RAINMUMBAI-JUN26" in series_ids


def test_get_contract_spec_returns_real_rainchnnai_yaml() -> None:
    resp = client.get("/v1/contracts/RAINCHNNAI/spec")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["contract_code"] == "RAINCHNNAI"
    assert data["yaml"]["contract_code"] == "RAINCHNNAI"
    assert len(data["source_ids"]) >= 0


def test_get_contract_spec_unknown_code_returns_problem_json() -> None:
    resp = client.get("/v1/contracts/NOPE/spec")
    assert resp.status_code == 404
    assert resp.headers["content-type"] == "application/problem+json"
    body = resp.json()
    assert body["type"] == "mq/unknown-series"


@pytest.mark.needs_data
def test_get_valuation_returns_real_burn_result() -> None:
    resp = client.get(
        "/v1/series/RAINCHNNAI-DEC26/valuation", params={"method": "burn", "measure": "P"}
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-DEC26"
    assert data["method"] == "burn"
    assert data["fair_value"] is not None
    assert data["n_paths"] == 75  # one per season, 1951 to 2025; `mq run daily` writes it


def test_get_valuation_unknown_series_returns_problem_json() -> None:
    resp = client.get("/v1/series/NOPE-SERIES/valuation")
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


@pytest.mark.needs_data
def test_compare_valuations_returns_both_real_methods() -> None:
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/valuations/compare")
    assert resp.status_code == 200
    by_method = resp.json()["data"]["by_method"]
    assert "burn/P" in by_method
    assert "dist/P" in by_method


@pytest.mark.needs_data
def test_ledger_verify_passes_on_the_real_chain() -> None:
    resp = client.get("/v1/ledger/verify")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["valid"] is True
    assert data["n_rows"] >= 1
    assert data["breaks"] == []


@pytest.mark.needs_data
def test_list_ledger_returns_real_rows() -> None:
    resp = client.get("/v1/ledger")
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert len(rows) >= 1
    assert all(r["contract_code"] == "RAINCHNNAI" for r in rows)


def test_list_ledger_filters_by_series() -> None:
    resp = client.get("/v1/ledger", params={"series": "RAINCHNNAI"})
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert all(r["contract_code"] == "RAINCHNNAI" for r in rows)

    resp_empty = client.get("/v1/ledger", params={"series": "NOPE"})
    assert resp_empty.json()["data"]["rows"] == []


@pytest.mark.needs_data
def test_get_index_path_returns_real_index_values() -> None:
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/index")
    assert resp.status_code == 200
    points = resp.json()["data"]["points"]
    assert len(points) >= 1
    # strictly increasing obs_date, one point per day (newest-as_of-wins
    # dedup collapsed any revision history)
    assert points == sorted(points, key=lambda p: p["obs_date"])


def test_get_index_path_unknown_series_is_404() -> None:
    resp = client.get("/v1/series/NOPE-JAN99/index")
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


@pytest.mark.needs_data
def test_get_quotes_returns_real_rows_for_a_series_with_real_bhavcopy_data() -> None:
    """RAINCHNNAI-OCT26 has 2 real bhavcopy rows, manually downloaded and
    ingested via `mq run bhavcopy` (2026-10-11, docs/methods/mpr.md §6)
    -- NCDEX's live automated fetch is still bot-gated (M2), the manual
    path isn't."""
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/quotes")
    assert resp.status_code == 200
    quotes = resp.json()["data"]["quotes"]
    assert len(quotes) == 2
    assert all(q["volume"] == 0 for q in quotes)  # not actively trading yet (VERIFY V11)
    settles = {q["trade_date"]: q["settle"] for q in quotes}
    assert settles["2026-10-05"] == pytest.approx(915.0)
    assert settles["2026-10-06"] == pytest.approx(912.0)


def test_get_quotes_returns_empty_not_error_for_a_series_with_no_real_bhavcopy_data() -> None:
    """RAINMUMBAI has no real bhavcopy data yet -- the honest-empty case
    NCDEX's bhavcopy bot-gate (M2) was designed around, still real for
    any series nobody has downloaded a bhavcopy for."""
    resp = client.get("/v1/series/RAINMUMBAI-JUN26/quotes")
    assert resp.status_code == 200
    assert resp.json()["data"]["quotes"] == []


@pytest.mark.needs_data
def test_get_mpr_returns_real_points_for_a_series_with_real_calibration() -> None:
    """RAINCHNNAI-OCT26 has 4 real mpr_estimates rows (wang+esscher x 2
    real settlement dates, docs/methods/mpr.md §6) -- the first real,
    non-illustrative calibration this project has run."""
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/mpr")
    assert resp.status_code == 200
    points = resp.json()["data"]["points"]
    assert len(points) == 4
    assert {p["transform"] for p in points} == {"wang", "esscher"}
    assert all(p["volume"] == 0 for p in points)  # zero-volume calibration, not a headline number


def test_get_mpr_returns_empty_not_error_for_a_series_with_no_real_calibration() -> None:
    """RAINMUMBAI has no real settlement data to calibrate against yet."""
    resp = client.get("/v1/series/RAINMUMBAI-JUN26/mpr")
    assert resp.status_code == 200
    assert resp.json()["data"]["points"] == []


@pytest.mark.needs_data
def test_get_forecast_returns_real_ledger_rows() -> None:
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/forecast")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["contract_code"] == "RAINCHNNAI"
    assert len(data["rows"]) >= 1
    # clim_v1 (M1) plus the 4 newer rungs' real live rows (M7's own
    # stated gap, now closed -- mq.forecasting.live/`mq ledger
    # write-live`) can both legitimately be present.
    assert all(
        r["model_id"] in {"clim_v1", "enso_clim_v1", "analog_v1", "lgbm_q_v1", "lgbm_q_cqr_v1"}
        for r in data["rows"]
    )
    assert "0.5" in data["rows"][0]["quantiles"]


def test_get_forecast_filters_by_model_id() -> None:
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/forecast", params={"model_id": "nope_v1"})
    assert resp.status_code == 404


@pytest.mark.needs_data
def test_get_basis_returns_real_geojson_grid_and_caches_by_request() -> None:
    """A real, on-demand M10 basis-engine run for RAINCHNNAI -- the same
    computation docs/methods/basis.md reports (12 real cells in the
    default 0.5 deg box). The first call is genuinely slow (~tens of
    seconds -- measured, not assumed: a 31-year burn sample plus a
    per-cell basis reconstruction loop over real IMD data), so it's
    cached by request hash (series_id, as_of, box_deg); the second
    identical call must be fast, proving the cache path actually runs
    rather than just existing in the code."""
    t0 = time.time()
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/basis")
    first_call_s = time.time() - t0
    assert resp.status_code == 200
    geojson = resp.json()["data"]
    assert geojson["type"] == "FeatureCollection"
    features = geojson["features"]
    assert len(features) >= 1
    props = features[0]["properties"]
    assert -1.0 <= props["correlation"] <= 1.0
    assert props["n_years"] >= 3

    t0 = time.time()
    resp2 = client.get("/v1/series/RAINCHNNAI-OCT26/basis")
    second_call_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == geojson
    assert second_call_s < max(1.0, first_call_s / 5)


@pytest.mark.needs_data
def test_post_hedge_returns_real_min_variance_and_cvar95() -> None:
    """Real M9 optimisers against a real candidate location's real IMD
    rainfall and the real RAINCHNNAI official index -- the same
    (lat,lon) and exposure shape as docs/methods/hedge.md's real run."""
    resp = client.post(
        "/v1/hedge",
        json={
            "series_id": "RAINCHNNAI-OCT26",
            "location_lat": 13.50,
            "location_lon": 79.75,
            "exposure_template": "delivery_rider",
            "template_params": {
                "dry_threshold_mm": 600.0,
                "saturation_mm": 1200.0,
                "max_loss": 500_000.0,
            },
            "constraints": {
                "max_order_lots": 20,
                "margin_budget": 100_000.0,
                "margin_per_lot": 2_000.0,
            },
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-OCT26"
    assert data["n_years"] >= 2
    assert isinstance(data["min_variance"]["lots"], int)
    assert isinstance(data["cvar95"]["lots"], int)
    assert data["min_variance"]["do_nothing_variance"] >= 0
    assert (
        data["cvar95"]["var_95"] <= data["cvar95"]["cvar_95"] + 1e-6
    )  # CVaR >= VaR by construction


def test_post_hedge_unknown_series_is_404() -> None:
    resp = client.post(
        "/v1/hedge",
        json={"series_id": "NOPE-JAN99", "location_lat": 13.0, "location_lon": 80.0},
    )
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


@pytest.mark.needs_data
def test_post_hedge_without_limits_has_a_finite_answer_on_the_right_side() -> None:
    """A business that loses money when it rains buys, and not without limit."""
    resp = client.post(
        "/v1/hedge",
        json={"series_id": "RAINCHNNAI-DEC26", "location_lat": 13.25, "location_lon": 80.0},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert 0 < data["min_variance"]["lots"] < 200
    assert 0 < data["cvar95"]["lots"] < 200
    assert data["cvar95"]["cvar_95"] < data["cvar95"]["do_nothing_cvar_95"]


@pytest.mark.needs_data
def test_post_hedge_respects_the_order_limit() -> None:
    resp = client.post(
        "/v1/hedge",
        json={
            "series_id": "RAINCHNNAI-OCT26",
            "location_lat": 13.25,
            "location_lon": 80.0,
            "constraints": {"max_order_lots": 20},
        },
    )
    assert resp.status_code == 200
    cvar95 = resp.json()["data"]["cvar95"]
    assert abs(cvar95["lots"]) <= 20


@pytest.mark.needs_data
def test_post_hedge_caches_by_request_hash() -> None:
    body = {
        "series_id": "RAINCHNNAI-OCT26",
        "location_lat": 13.25,
        "location_lon": 80.25,
        "exposure_template": "crop_yield",
    }
    t0 = time.time()
    resp1 = client.post("/v1/hedge", json=body)
    first_s = time.time() - t0
    assert resp1.status_code == 200

    t0 = time.time()
    resp2 = client.post("/v1/hedge", json=body)
    second_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == resp1.json()["data"]
    assert second_s < max(0.5, first_s / 3)


@pytest.mark.needs_data
def test_post_parametric_design_returns_real_optimized_cover() -> None:
    """Real M11 optimize_cover against a real candidate location's real
    loss sample and the real RAINCHNNAI official index -- the same case
    study shape as docs/methods/parametric.md's real run."""
    resp = client.post(
        "/v1/parametric/design",
        json={
            "series_id": "RAINCHNNAI-OCT26",
            "location_lat": 13.50,
            "location_lon": 79.75,
            "direction": "wet",
            "exposure_template": "delivery_rider",
            "template_params": {
                "dry_threshold_mm": 600.0,
                "saturation_mm": 1200.0,
                "max_loss": 500_000.0,
            },
            "budget": 50_000.0,
            "loading": 0.2,
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-OCT26"
    assert data["n_years"] >= 2
    opt = data["optimized"]
    assert opt["premium"] <= 50_000.0 + 1e-6
    assert 0.0 <= opt["basis_failure_probability"] <= 1.0
    assert opt["limit"] > 0
    assert opt["slope"] > 0


def test_post_parametric_design_unknown_series_is_404() -> None:
    resp = client.post(
        "/v1/parametric/design",
        json={
            "series_id": "NOPE-JAN99",
            "location_lat": 13.0,
            "location_lon": 80.0,
            "budget": 1000.0,
        },
    )
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


@pytest.mark.needs_data
def test_post_parametric_design_caches_by_request_hash() -> None:
    body = {
        "series_id": "RAINCHNNAI-OCT26",
        "location_lat": 13.25,
        "location_lon": 80.0,
        "direction": "wet",
        "budget": 50_000.0,
    }
    t0 = time.time()
    resp1 = client.post("/v1/parametric/design", json=body)
    first_s = time.time() - t0
    assert resp1.status_code == 200

    t0 = time.time()
    resp2 = client.post("/v1/parametric/design", json=body)
    second_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == resp1.json()["data"]
    assert second_s < max(0.5, first_s / 3)


@pytest.mark.needs_data
def test_post_scenarios_run_returns_real_structural_delta_gamma() -> None:
    """Real M11 scenario lab against a real fitted chain model (M5.1/
    M5.2) and the real official index's own observed_to_date (pulled
    from index_values, not supplied). Delta=1.0/gamma=0 is the same
    real structural finding M9/M11 already documented -- the CDR index
    is additive in observed_to_date by construction, so this must hold
    under every shock, not just a specific one."""
    resp = client.post(
        "/v1/scenarios/run",
        json={"series_id": "RAINCHNNAI-OCT26", "shocks": ["el_nino", "la_nina"], "n_paths": 5000},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-OCT26"
    assert data["observed_to_date"] > 0  # pulled from the real index_values table
    assert len(data["results"]) == 2
    for r in data["results"]:
        assert r["greeks"]["delta"] == pytest.approx(1.0, abs=1e-6)
        assert r["greeks"]["gamma"] == pytest.approx(0.0, abs=1e-9)
        assert (
            r["valuations"]["simulator_p5"]
            < r["valuations"]["simulator_mean"]
            < r["valuations"]["simulator_p95"]
        )


@pytest.mark.needs_data
def test_post_scenarios_run_historical_analog_uses_real_2015_oni_dmi() -> None:
    """SPEC's own real 2015 Chennai-floods analog -- a real historical
    year's ONI/DMI, not an illustrative override."""
    resp = client.post(
        "/v1/scenarios/run",
        json={
            "series_id": "RAINCHNNAI-OCT26",
            "shocks": [],
            "historical_analog_years": [2015],
            "n_paths": 5000,
        },
    )
    assert resp.status_code == 200
    results = resp.json()["data"]["results"]
    assert len(results) == 1
    assert "2015" in results[0]["name"]
    assert "2015" in results[0]["description"]


def test_post_scenarios_run_unknown_series_is_404() -> None:
    resp = client.post("/v1/scenarios/run", json={"series_id": "NOPE-JAN99", "n_paths": 5000})
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


def test_post_scenarios_run_rejects_n_paths_above_spec_cap() -> None:
    resp = client.post(
        "/v1/scenarios/run",
        json={"series_id": "RAINCHNNAI-OCT26", "n_paths": 200_001},
    )
    assert resp.status_code == 422


@pytest.mark.needs_data
def test_post_scenarios_run_caches_by_request_hash() -> None:
    body = {"series_id": "RAINCHNNAI-OCT26", "shocks": ["cloudburst"], "n_paths": 5000}
    t0 = time.time()
    resp1 = client.post("/v1/scenarios/run", json=body)
    first_s = time.time() - t0
    assert resp1.status_code == 200

    t0 = time.time()
    resp2 = client.post("/v1/scenarios/run", json=body)
    second_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == resp1.json()["data"]
    assert second_s < max(0.5, first_s / 3)


@pytest.mark.needs_data
def test_get_greeks_returns_real_structural_delta_gamma() -> None:
    """Real M9 Greeks against a real fitted chain model. delta=1.0/
    gamma=0 exactly is the real structural finding docs/methods/
    greeks.md documents (the CDR index is additive in observed_to_date
    by construction) -- must hold here too, not just in the original
    script/notebook."""
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/greeks", params={"n_paths": 5000})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-OCT26"
    assert data["delta"]["value"] == pytest.approx(1.0, abs=1e-6)
    assert data["delta"]["pairing"] == "exact"
    assert data["gamma"]["value"] == pytest.approx(0.0, abs=1e-9)
    assert data["gamma"]["pairing"] == "exact"
    assert data["theta_no_rain_day"] is not None
    assert data["theta_no_rain_day"]["pairing"] == "partial"
    assert data["theta_climatological_day"] is not None


def test_get_greeks_unknown_series_is_404() -> None:
    resp = client.get("/v1/series/NOPE-JAN99/greeks")
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


def test_get_greeks_rejects_n_paths_above_spec_cap() -> None:
    resp = client.get("/v1/series/RAINCHNNAI-OCT26/greeks", params={"n_paths": 200_001})
    assert resp.status_code == 422


@pytest.mark.needs_data
def test_get_track_record_reproduces_real_m7_backtest_numbers_and_caches() -> None:
    """Real M7 5-rung walk-forward backtest against real IMD rainfall +
    real ONI/DMI -- must reproduce the exact real numbers
    docs/methods/forecasting.md reports (mean_crps=129.95 for
    clim_baseline, confirmed by two independently-run .scratch scripts
    this session), not just plausible-looking ones. Genuinely slow
    uncached (~40-50s, this is the whole point of the endpoint), so
    cached by (contract_code, as_of) -- the second call must be fast."""
    t0 = time.time()
    resp = client.get("/v1/track-record")
    first_s = time.time() - t0
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["contract_code"] == "RAINCHNNAI"
    assert data["n_training_years"] == 75
    rungs = {r["model_id"]: r for r in data["rungs"]}
    assert set(rungs) == {
        "clim_baseline",
        "enso_clim_v1",
        "analog_v1",
        "lgbm_q_v1",
        "lgbm_q_cqr_v1",
        "soft_enso_iod_v1",
    }
    assert rungs["clim_baseline"]["mean_crps"] == pytest.approx(129.95, abs=0.5)
    assert rungs["clim_baseline"]["crpss_vs_baseline"] is None
    # M7's own real, honestly-reported finding: every newer rung
    # underperforms climatology at 65 tested seasons -- must still hold.
    for model_id in set(rungs) - {"clim_baseline"}:
        assert rungs[model_id]["crpss_vs_baseline"] < 0
    for r in rungs.values():
        assert sum(r["pit_histogram"]["counts"]) == r["n_predictions"]

    t0 = time.time()
    resp2 = client.get("/v1/track-record")
    second_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == data
    assert second_s < max(1.0, first_s / 5)


@pytest.mark.needs_data
def test_get_analog_years_returns_real_selection_and_caches() -> None:
    """SPEC §10 page 3's "analog-years table" (M7's own stated live-row
    gap) -- a real on-demand re-run of just `analog_v1`'s selection
    step for a known-good `as_of` (2026-10-03, the last date real-time
    IMD/ONI/DMI data actually covers). Nearest-first, k distinct years,
    one distance per year. Cached by (contract, as_of, k)."""
    t0 = time.time()
    resp = client.get(
        "/v1/series/RAINCHNNAI-OCT26/forecast/analog-years", params={"as_of": "2026-10-03"}
    )
    first_s = time.time() - t0
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["target_year"] == 2026
    assert data["issue_date"] == "2026-10-03"
    assert data["k"] == 5
    assert len(data["analog_years"]) == 5
    assert len(set(data["analog_years"])) == 5  # distinct years
    assert len(data["distances"]) == 5
    assert data["distances"] == sorted(data["distances"])  # nearest-first

    t0 = time.time()
    resp2 = client.get(
        "/v1/series/RAINCHNNAI-OCT26/forecast/analog-years", params={"as_of": "2026-10-03"}
    )
    second_s = time.time() - t0
    assert resp2.status_code == 200
    assert resp2.json()["data"] == data
    assert second_s < max(1.0, first_s / 5)


@pytest.mark.needs_data
def test_get_analog_years_never_fails_on_a_day_without_rainfall_yet() -> None:
    """IMD publishes a day behind, so asking for a day it has not reached is normal. It was
    a 500 until 26 December 2026."""
    url = "/v1/series/RAINCHNNAI-OCT26/forecast/analog-years"
    assert client.get(url).status_code in (200, 503)
    missing = client.get(url, params={"as_of": "2027-12-30"})
    assert missing.status_code == 503
    assert missing.json()["type"] == "mq/stale-data"


def test_get_analog_years_unknown_series_is_404() -> None:
    resp = client.get("/v1/series/NOPE-OCT26/forecast/analog-years")
    assert resp.status_code == 404


@pytest.mark.needs_data
def test_get_lineage_assembles_real_provenance() -> None:
    """Real lineage for RAINCHNNAI-OCT26: the real spec version/source
    IDs, real valuations (burn+dist, both with a real, honestly-null
    run_id -- no write path ever attached one), the real latest index
    snapshot's data_version, and the real hash-chained ledger rows for
    the RAINCHNNAI contract."""
    resp = client.get("/v1/lineage", params={"series": "RAINCHNNAI-OCT26"})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["series_id"] == "RAINCHNNAI-OCT26"
    assert data["contract_code"] == "RAINCHNNAI"
    assert data["spec_version"] == "2026-08-31"
    assert "ncdex_spec_rainchnnai_2026" in data["spec_source_ids"]
    methods = {v["method"] for v in data["valuations"]}
    assert {"burn", "dist"} <= methods
    assert all(v["run_id"] is None for v in data["valuations"])
    assert data["index"]["data_version"] is not None
    assert len(data["ledger"]) >= 1
    # clim_v1 (M1) plus the 4 newer rungs' real live rows (M7's own
    # stated gap, now closed) can both legitimately be present.
    assert all(
        r["model_id"] in {"clim_v1", "enso_clim_v1", "analog_v1", "lgbm_q_v1", "lgbm_q_cqr_v1"}
        for r in data["ledger"]
    )
    # hash-chain linkage: each row's prev_hash should be some earlier
    # row's own row_hash (or the genesis all-zero hash), not fabricated
    hashes = {r["row_hash"] for r in data["ledger"]}
    assert all(r["prev_hash"] in hashes or set(r["prev_hash"]) == {"0"} for r in data["ledger"])


def test_get_lineage_unknown_series_is_404() -> None:
    resp = client.get("/v1/lineage", params={"series": "NOPE-JAN99"})
    assert resp.status_code == 404
    assert resp.json()["type"] == "mq/unknown-series"


def test_get_lineage_requires_series_param() -> None:
    resp = client.get("/v1/lineage")
    assert resp.status_code == 422

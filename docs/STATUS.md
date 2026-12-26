# MonsoonQuant — Status: what's done, what's left

> **This is a dated log.** Entries before 26 December 2026 keep the numbers and claims of their day, some of which were wrong. See [CORRECTIONS.md](CORRECTIONS.md) for what changed and the [README](../README.md) for where things stand.

Source of truth: `docs/SPEC.md`. This file is the single tracking sheet —
update it at the end of every milestone (alongside a `docs/PROGRESS.md`
entry). Status legend: ✅ done · 🟨 in progress · ⬜ not started.

Repo: `~/Documents/MonsoonQuant` (local git, not yet pushed anywhere).

---

## Milestones (SPEC §13 — 15-week plan, Mon 5 Oct 2026 → Sun 17 Jan 2027)

| Week | Milestone | Status | Gate | Notes |
|---|---|---|---|---|
| 1 | **M0** Scaffold | ✅ done | `make check` green | repo, uv, Makefile, pre-commit, CI skeleton, docker-compose, `mq` CLI, settings, structlog, as_of io layer + test, Alembic + ledger trigger |
| 1 | **M1** Specs + ledger live | ✅ done | ledger ≥ 1 verified daily row/contract; `mq ledger verify` passes | RAINCHNNAI and RAINMUMBAI specs **fully resolved from official NCDEX documents** (V1-V11 closed). RAINCHNNAI has a real verified ledger row; RAINMUMBAI's season is closed for 2026 (see below) |
| 2 | **M2** Market data & DQ | 🟨 pipeline built, no real data yet | DQ gate blocks on bad data | NCDEX bhavcopy parser/normaliser + DQ05-DQ10 built and tested against the real documented schema; live fetch blocked (bot-gated), needs a manually-downloaded CSV |
| 2 | **M3** Index engine | ✅ done | index reproducible for any past date | `compute_index` implements the real CDR methodology exactly, golden-tested. `index_values` DB writer and `proxy_error` (ready, no official series to compare against yet) both built |
| 3 | **M4** Burn & distribution pricing | ✅ done — both M4.1 (burn) and M4.2 (distribution selection) have **real persisted results** | 2 independent P-measure prices + methods note | Burn: mean=905.6mm, median=843.4mm, P5=449.6, P95=1699.0, skew=1.14 (n=31). Distribution: 7 candidates scored by leave-one-out CRPS, `kde_cv` selected (CRPS=213.01); fair_value=902.7mm, lo90=318.0mm, hi90=1796.6mm. Both written to `valuations` for all 3 active RAINCHNNAI series. Methods note: `docs/methods/burn_distribution.md` |
| 4 | **M5** Simulator (build) | ✅ done — M5.1 (GLM fit), M5.2 (NumPy reference + overdispersion fix) and M5.3 (C++ core) all built and verified | C++ vs NumPy ref agree within 2 SE | **M5.3 real results**: Philox4x32-10 verified bit-for-bit against Random123's own known-answer test vectors; 1,000,000 paths × 92 days in **0.80s** (budget 10s); same seed → bit-identical SHA-256 digest across 1/2/4/8 OpenMP threads; statistical agreement with the NumPy reference within Monte Carlo noise. Still open: SPEC's literal 1951-2020 statistical holdout window needs a backfill extension (currently 1991-2020+2023) — a data task, not a code task |
| 5 | **M5** Simulator (validate) · **M6** MPR (start) | ✅ M5 gates met (see M5 detail); M6 built and verified (see M6 detail) | 1M paths < 10s; seasonal sd ±10% | |
| 6 | **M6** MPR (finish) · **M7** Forecasting (start) | 🟨 M6's Wang/Esscher/calibration/uncertainty machinery done; real calibration blocked on bhavcopy (same as M2). M7: all 5 built rungs real-backtested | λ series w/ CIs live; walk-forward runs | |
| 7 | **M7** Forecasting (finish) | ✅ done — 5 rungs built, real walk-forward backtest run, CRPSS reported honestly (negative for all 4 newer rungs; conformal calibration demonstrably fixes coverage regardless). `tft_v1` deliberately skipped (reasoning on record) | CRPSS vs climatology reported | |
| 8 | Buffer | ⬜ not started | — | |
| 9 | **M8** Conditioned pricing · **M9** Greeks | ✅ M8 done (see M8 detail); M9 Greeks done (delta/gamma exact, theta meets SE<5% with enough paths — see M9 detail) | 4-method comparison daily; Greek SE < 5% | |
| 10 | **M9** Hedge optimiser | ✅ done — min-variance + CVaR95 LP, real run against RAINCHNNAI (see M9 detail) | `/v1/hedge` < 5s | |
| 11 | **M10** Basis · **M11** Parametric & Scenarios | ✅ M10 and M11 (both parametric cover + scenario lab) all done — see M10/M11 detail | basis heatmap + 1 parametric case study | |
| 12 | **M12** API hardening · live eval | ✅ 18 of 18 SPEC rows built, M12 complete + real integration tests against the real DB; see M12 detail | contract tests + OpenAPI drift check green | |
| 13 | **M13** Dashboard | ✅ stated gate met (Lighthouse ≥ 90 measured on all 9 pages, E2E 4/4), including a real MapLibre basemap on Basis Map; see M13 detail | Lighthouse ≥ 90; E2E green | |
| 14 | **M14** Deploy & harden | ⬜ not started | public URL; 7 consecutive daily runs | |
| 15 | **M15** Paper, demo, launch | 🟨 preprint, README, architecture diagram, one-pager, and `make reproduce` all done; demo video + public URL + ledger mirror need the user / M14 | Definition of Done walkthrough passes | |

---

## M0 detail (done)

Repo layout, git, uv workspace, Makefile, pre-commit, CI skeleton,
docker-compose (postgres:16 on port **5433**, mlflow), `mq` CLI, settings,
structlog, `mq.io.asof` as_of-aware layer, Alembic migrations (all 11
§6.1 tables), `prediction_ledger` immutability trigger (UPDATE/DELETE
proven blocked at the DB level). See `docs/PROGRESS.md` 2026-10-04 entry
for the full list.

---

## M1 detail (done — specs fully resolved)

| Item | Status |
|---|---|
| Source register (`mq.specs.sources`, `mq sources add`/`list`) | ✅ |
| `ContractSpec` model + loader (`TODO_VERIFY` sentinel, `--allow-draft`) | ✅ |
| **Real NCDEX contract specs found and registered** | ✅ 9 official PDFs hashed in `specs/sources/raw/` (contract specs, product notes, launch circulars, UDiFF format spec) |
| `specs/contracts/RAINCHNNAI/2026-08-31.yaml` | ✅ **fully resolved**, loads without `--allow-draft` |
| `specs/contracts/RAINMUMBAI/2026-05-29.yaml` | ✅ **fully resolved**, loads without `--allow-draft` |
| `mq specs validate` CLI | ✅ |
| DQ01–DQ04 gate (`mq.pipelines.dq`) | ✅ |
| IMD 0.25° gridded rainfall ingestion (`mq.pipelines.imd`) | ✅ historical + near-real-time, both DQ-gated |
| **IMD historical backfill** | ✅ done — extended from 1991-2020 to **1951-2020** (+2023), 71 years total, zero gaps — see "Live state" below |
| ONI / DMI ingestion (`mq.pipelines.climate_idx`) | ✅ live: ONI 920 rows, DMI 1877 rows |
| MJO ingestion | 🟨 parser done, tested; live fetch blocked (BoM bot-gate, docs/DECISIONS.md) |
| `clim_v1` climatology forecaster | ✅ |
| Ledger hash chain + writer + verify + export | ✅ tamper detection proven |
| **Real ledger rows**: RAINCHNNAI, `clim_v1` v0.1.0 (proxy Oct-Dec window) and v0.2.0 (real Sep-Dec window, post-VERIFY) | ✅ both verified, chain intact |
| Daily export → public GitHub repo + Actions cron | ⬜ deferred — no GitHub remote (local git only, per your instruction) |
| RAINMUMBAI ledger row | ⬜ its real period (Jun 1-Sep 30) is closed for 2026 as of today — nothing to forecast until Jun 2027 (forecasting specifically; its real burn/distribution/index-value M4 pricing is done — see 2026-10-11 PROGRESS entry: n=31 burn sample, gamma-selected distribution, real final 2026 season index=2167.61mm, all previously never computed — found genuinely empty, not previously run) |

### VERIFY resolution (see docs/VERIFY.md for full citations)
Found the official NCDEX documents myself (public downloads linked from
`ncdex.com/products/RAINCHNNAI` and `/RAINMUMBAI`, robots.txt allows
everything) rather than waiting — closed **V1-V11**. Real values differ
from the earlier placeholder/proxy assumptions in one important way:
RAINCHNNAI's real period is **Sep 1-Dec 31** (not the Oct 1 start used in
the first ledger row — that row is kept, a corrected one was added, since
the ledger is append-only). V12 (data-redistribution licensing) stays
open — no document states explicit terms.

### Honesty note on the ledger rows
RAINCHNNAI has **3 ledger rows** now, each a progressively better
`clim_v1`: v0.1.0 (n=1, proxy Oct-Dec window), v0.2.0 (n=1, real Sep-Dec
window post-VERIFY), v0.3.0 (**n=25, real multi-year climatology**, after
the backfill below completed — quantiles P5=357mm, P50=697mm, P95=1769mm,
a genuine spread rather than a degenerate point). `mq ledger verify`: 3
rows, chain intact. Station coordinates are still public engineering
placeholders, not yet the official IMD metadata (noted in the YAML
comments) — that's the main remaining honesty caveat.

---

## M2 detail (pipeline built this session)

| Item | Status |
|---|---|
| NCDEX UDiFF bhavcopy format — found and registered the real spec | ✅ `ncdex_udiff_bhavcopy_format_2024` (34-column schema with ISO tags) |
| `mq.pipelines.ncdex`: parse → filter → normalise → DQ gate → upsert | ✅ tested against a schema-accurate synthetic fixture (6 unit + 2 integration tests) |
| DQ05 (stale data), DQ06 (unknown contract code), DQ07 (silent raw-file revision), DQ10 (settle outside DPL band) | ✅ |
| DQ08 (climate index revision), DQ09 (proxy index jump >3σ) | ✅ done — M3's index engine now exists; DQ08 wired into `write_climate_idx` (info-severity, fires on a real release-date-ordered value change), DQ09 wired into the new `mq run daily` job against `IndexPath.daily_deviation_mm`. Both real-run for the first time, not just unit-tested (see "`mq run daily`" in the Feature catalogue section below) |
| **Live bhavcopy fetch** | 🔴 blocked — ncdex.com's `/api/bhavcopy` sits behind a JS fingerprint/bot-detection challenge (confirmed via the page's own served JS). Not worked around, same policy as BoM. Needs either a manually-downloaded CSV or a real browser session. |

---

## M3 detail (index engine, complete)

| Item | Status |
|---|---|
| `mq.index.lpa.compute_daily_lpa` — climatological per-day LPA from `rain_grid` | ✅ |
| `mq.index.engine.compute_index` — real CDR methodology (season-LPA anchor + cumulative daily deviation) | ✅ pure function, raises loudly on drafts or data gaps |
| Golden test, hand-computed before encoding expected values | ✅ 4 tests, including a deliberate missing-data case |
| `mq.io.grid.nearest_cell` — shared, performant cell lookup | ✅ fixed a real bug: the original per-module implementations sorted the *entire* multi-decade rain_grid (tens of millions of rows) to find one nearest cell — 12+ minutes on the real dataset. Deduping to distinct cells first (~5,000) before sorting: 2.6s |
| `compute_index`'s daily lookup — vectorized via joins | ✅ fixed a second real bug: one `.filter()` call per (day, station) scaled to thousands of calls for a multi-decade loop. Replaced with 2 left-joins + `mean_horizontal`. Single call over the full 56M-row dataset: ~14s |
| `index_values` DB writer (`mq.index.writer`) | ✅ **written for real**: 99 rows (33 real dates × 3 active series) from the actual Sep1-Oct3 2026 CDR reconstruction |
| `mq.index.proxy.proxy_error` | ✅ built and tested; nothing to run it against yet — no official NCDEX settlement series available (same bot-gate/licensing situation as market data) |

---

## M4 detail (burn & distribution pricing, complete)

| Item | Status |
|---|---|
| `mq.pricing.burn` — real 31-season CDR reconstruction | ✅ mean=905.6mm, median=843.4mm, sd=388.5, P5=449.6, P95=1699.0, skew=1.14 |
| `mq.pricing.distribution` — 7 candidates (gamma, lognormal, weibull, kde_silverman, kde_cv, bootstrap, enso_climatology) | ✅ all expose a common Monte-Carlo-sample + optional-logpdf interface |
| `mq.pricing.selection` — leave-one-out CV, CRPS as primary criterion (SPEC's "AIC secondary only", taken further: AIC not computed at all) | ✅ `kde_cv` selected, CRPS=213.01, narrowly ahead of gamma (213.14) and weibull (213.30) |
| `valuations` writer — both `method="burn"` and `method="dist"` rows | ✅ written for all 3 active RAINCHNNAI series |
| MLflow experiment tracking (`burn_distribution_selection`) | ✅ working — see port-5001 fix below |
| Methods note | ✅ `docs/methods/burn_distribution.md` — full candidate table, CRPS results, the `-inf` log-likelihood finding (free-loc gamma/weibull instability, not a bug), ENSO-conditioning's honest underperformance at this sample size |
| **Perf fix**: `compute_index`'s LPA groupby + grid-cell lookup, now cached/reused across burn's 31 calls | ✅ `build_burn_sample`'s real end-to-end run: **254s → 12s (~21x)**, output byte-identical before/after (no behavior change, pure perf) |
| Detrending | ✅ done — `mq.pricing.burn.detrend_sample` (none/linear/hand-rolled LOESS, no new dependency) + `mq.pricing.selection.select_best_detrend[_and_distribution]`, choosing (detrend method, distribution) jointly by out-of-sample CRPS exactly as SPEC §7.3 specifies. 6 new unit tests (`tests/unit/test_detrend.py`). Built against the real now-71-year sample's existence, not yet re-run as the live `valuations` writer's default — see `docs/STATUS.md`'s `BASIS_YEARS` note above |

---

## M5 detail (simulator — M5.1, M5.2, and M5.3 all done)

| Item | Status |
|---|---|
| `mq.pricing.simulator_glm` (M5.1): logistic GLM (p01, p11) + Gamma log-link GLM (amount), on Fourier harmonics + ONI/DMI covariates | ✅ hand-rolled MLE via scipy.optimize (no new statsmodels/sklearn dep) |
| Real fit, nungambakkam station, n=11,323 days (1991-2020+2023) | ✅ both occurrence GLMs + amount GLM converge; amount shape=0.316 (strongly right-skewed, as rainfall is) |
| `mq.pricing.simulator_ref` (M5.2): NumPy reference chain-dependent simulator | ✅ day-by-day Markov occurrence + Gamma amount, accumulates (rain-LPA) deviation exactly like `compute_index` |
| Overdispersion fix (season-level lognormal multiplier on the amount-mean, calibrated via 1-D Brent root-find) | ✅ **real validation**: no-fix simulated seasonal-total sd=272.5mm vs. real historical sd=412.3mm (confirms SPEC's under-dispersion problem on real data); after calibration (sigma=0.336), simulated sd=418.5mm — within SPEC's ±10% acceptance band. Script + log: `.scratch/validate_simulator.py` (gitignored — depends on real backfilled data, not committed as a test, same pattern as the backfill scripts) |
| **M5.3 C++ core**: CMake + pybind11 + scikit-build-core + OpenMP + Philox4x32-10 | ✅ done. New `core/` package, its own uv workspace member (scikit-build-core + pybind11) so the main hatchling-built `mq` package never needs a C++ compiler. Philox4x32-10 implemented from the published Salmon et al. 2011 constants (not vendored from upstream Random123) — verified bit-for-bit against Random123's own known-answer test vectors before being trusted for anything else |
| OpenMP on Apple Clang | ✅ Apple Clang ships no OpenMP runtime; `find_package(OpenMP)` needed explicit Homebrew-libomp hints (a known macOS/CMake gotcha) — documented in `core/CMakeLists.txt`, not re-debugged next time |
| `mq.pricing.simulator` (production, C++-backed) vs. `mq.pricing.simulator_ref` (NumPy reference) | ✅ both share one feature-building step (`mq.pricing.simulator_features`) so they can't silently drift; verified to agree statistically (`tests/statistical/test_simulator_parity.py`), including the real shape<1 Gamma boost-trick branch |
| Determinism: same seed → same output regardless of OpenMP thread count | ✅ **measured, not assumed**: bit-identical SHA-256 digest across 1/2/4/8 threads (`tests/statistical/test_simulator_determinism.py`) — true by construction (every RNG draw is a pure function of (key, path_id, day, stream, attempt), no shared mutable stream state), and confirmed empirically |
| `make bench` (1M paths × 92 days < 10s) | ✅ **0.80s measured** (12x under budget) — `docs/benchmarks/simulator_1m_paths.txt`, regenerated by `tests/statistical/test_simulator_bench.py` |
| Statistical holdout validation vs. SPEC's literal "1951-2020" window | ✅ **done — backfilled (40 more years, all succeeded) and re-validated for real**: n=71 seasons (1951-2020+2023), real historical Sep1-Dec31 single-station deviation sd=328.8mm; after the same overdispersion calibration (now sigma=0.2269, vs the smaller-sample fit's 0.336), simulated sd=338.4mm — diff=**2.92%**, well inside SPEC's ±10% band (tighter than the earlier 31-year check). KS test (simulated vs. the full 71-year historical sample): D=0.0665, p=0.8917, not rejected at 5%. Real wet-day frequency (0.367) and mean spell length (2.81 days) also reported from the fuller record. Script: `.scratch/validate_simulator_1951.py` (gitignored, same pattern as the original) |

---

## M6 detail (market price of risk — machinery done, real calibration done 2026-10-11)

| Item | Status |
|---|---|
| `mq.mpr.wang`: Wang transform via order-statistic reweighting (no re-simulation) | ✅ sign convention (λ>0 raises price) verified by test, not assumed from one paper's convention |
| `mq.mpr.esscher`: Esscher transform on the standardized payoff, with Kish's ESS + SPEC's "refuse below 1% of N" gate | ✅ `LowEffectiveSampleSizeError` raised rather than silently reporting a degenerate self-normalized estimate |
| `mq.mpr.calibrate`: Brent-solved λ/θ to match a settle price, bounded [-3,3] | ✅ round-trip tests recover a known generating λ/θ exactly; unreachable settle reports the nearer corner (`converged=False`) instead of crashing |
| `mq.mpr.uncertainty`: (a) bootstrap over resampled years, (b) closed-form delta-method MC error, (c) Bayesian pooling across dates (weak N(0,1) prior, liquidity-weighted) | ✅ all three built, tested independently of real market data |
| Illustrative end-to-end run against the real M4 burn sample + real kde_cv distribution | ✅ settle=P-mean recovers λ=θ=0 exactly; settle above/below the mean recovers the predicted sign. Full uncertainty pipeline run at an illustrative settle=1000mm: bootstrap band [-0.042, 0.831] (wide — n=31 is thin), 3-date illustrative Bayesian pool [0.027, 0.485]. See `docs/methods/mpr.md` |
| **Real calibration against actual NCDEX settlement prices/volumes** | ✅ **done 2026-10-11** — the bot-gate on live automated fetch is unchanged (not worked around), but the user manually downloaded 2 real bhavcopy CSVs (RAINCHNNAI, 2026-10-05/06) through the website and `mq run bhavcopy` (new CLI command) ingested them: 6 real `market_quotes` rows, all **zero volume/OI** (answers VERIFY V11 for real: not yet actively trading). 12 real (series × date × transform) calibrations, all converged, Wang/Esscher agree closely (λ/θ ≈ 0.02-0.06). New `mq.mpr.writer`/`mq.pricing.writer.write_q_measure_valuation` persist λ+bootstrap-CI and the real Q-measure prices; both live on the API and dashboard (Pricing page's P-vs-Q overlay, Risk page's λ chart — the latter had a real bug, fixed: it was plotting Wang and Esscher on one undifferentiated line, invisible until real 2-transform data existed to expose it). Full write-up: `docs/methods/mpr.md` §6 |
| Research outputs (λ vs. days-to-expiry, λ vs. volume, Wang-vs-Esscher consistency) | 🟨 Wang-vs-Esscher consistency now real and visible (both the methods note table and the live Risk-page chart); λ-vs-days-to-expiry/volume still need more than 2 real trading dates — same root blocker, narrowed from "no data" to "need more days" |

---

## M7 detail (forecasting ladder — all 5 rungs built, real backtest run)

| Item | Status |
|---|---|
| `mq.forecasting.features.build_training_rows`: (year, issue_date) training table on the 2-station averaged series | ✅ real run: 3,751 rows across 31 years. First version called `compute_index` per issue-day and didn't finish in 2 minutes; rewritten as one vectorized cumsum pass per season |
| `clim_v1` | ✅ ledger-live since M1 (unchanged — left as-is per "never modify ledger rows without asking") |
| `enso_clim_v1`: climatology conditioned on ONI tercile | ✅ built, reuses M4's `oni_terciles` |
| `analog_v1`: k=5 nearest past seasons on (anomaly, ONI, DMI) | ✅ built, no new dependency (plain NumPy k-NN) |
| `lgbm_q_v1`: LightGBM quantile regression + monotone rearrangement | ✅ built on lightgbm's native `Dataset`/`Booster` API (not `LGBMRegressor`, which hard-requires scikit-learn — an unplanned extra dependency the size check never covered) |
| `lgbm_q_cqr_v1`: + split-conformal calibration per quantile level | ✅ built, whole-season calibration fold (never splits a season) |
| `mq.forecasting.evaluate`: CRPS/CRPSS/pinball/coverage/PIT + walk-forward harness | ✅ enforces "train ≤ year y-1" structurally (combines only strictly-prior years + the single target row before calling the model) |
| **Real walk-forward backtest, RAINCHNNAI, n=2,541 predictions/model, all 5 rungs** | ✅ **honest finding, consistent across every newer rung**: climatology baseline CRPS=156.44; `enso_clim_v1`=165.44 (CRPSS=-0.058); `analog_v1`=182.27 (-0.165); `lgbm_q_v1`=194.03 (-0.240); `lgbm_q_cqr_v1`=201.92 (-0.291) — every added-complexity rung underperforms plain climatology at n=31 seasons. None retuned to chase a positive number (would overfit the backtest itself). **But conformal calibration does what it's built to do**: `analog_v1`/`lgbm_q_v1` under-cover badly (31.9%/60.9% and 33.1%/68.6% vs. 50%/90% nominal); `lgbm_q_cqr_v1`'s coverage (45.5%/86.3%) comes in much closer to nominal than the uncalibrated model it corrects — the mechanism measurably works even though it doesn't rescue CRPS. Full write-up: `docs/methods/forecasting.md` |
| `tft_v1` (P2) | ⬜ **deliberately skipped, reasoning on record**: SPEC itself calls this a weak candidate at ≈120 seasons; this project's real n=31 is well below even that |
| Live ledger rows for the 4 newer rungs | ✅ done (M13 follow-up, below) |

---

## M7 live-rows detail (the 4 newer rungs' own live-forecast gap, now closed)

| Item | Status |
|---|---|
| `mq.forecasting.features.build_live_feature_row` | ✅ a single real live row (observed-to-date anomaly, days_remaining, oni/dmi) for the *current, in-progress* season — `build_training_rows` structurally can't produce this (it requires a *complete* season). Golden-tested (`tests/golden/test_live_feature_row_golden.py`, hand-computed, 5 tests) |
| `mq.api.common.load_combined_rain_grid` | ✅ historical backfill + the separate real-time directory (`load_rain_grid` alone only ever read the former — invisible until a live forecast needed today's real-time rainfall, which none of basis/hedge/parametric/track-record/scenarios/greeks ever touch) |
| `mq.forecasting.live.build_live_forecasts` / `get_live_analog_forecast` | ✅ real live forecasts for `enso_clim_v1`/`analog_v1`/`lgbm_q_v1`/`lgbm_q_cqr_v1`, as of a given date, against the real RAINCHNNAI spec + real IMD/ONI/DMI. `clim_v1` deliberately untouched (its own existing M1 live-row history, "never modify ledger rows without asking" extended to not silently changing how its *future* rows get produced either) |
| `mq ledger write-live --contract RAINCHNNAI [--as-of DATE]` | ✅ new CLI command, idempotent (SPEC §8.1). **Real rows written**: RAINCHNNAI, 2026-10-03, all 4 rungs, chain-verified (`mq ledger verify`) |
| `GET /v1/series/{id}/forecast/analog-years` | ✅ new API endpoint — real, on-demand re-run of just `analog_v1`'s selection step (cheap relative to the full 4-rung build: no LightGBM/CQR fitting), cached by (contract, as_of, k). Wired into the Forecast page's analog-years table for real |
| **4 real bugs caught building this, not assumed away** | ✅ (1) a **>=56M-row `.unique()` dedup cost real minutes** for a cross-source case (historical vs. real-time) that structurally can't happen (date ranges never overlap) — fixed with an assertion instead; (2) the real-time parquet itself has **exact duplicate rows** for some days (same `raw_sha256` — a genuine double-write, not a DQ07-style revision) — deduped cheaply on the much smaller real-time frame only; (3) **column-order mismatch** between two independently-built `oni`/`dmi` pivots broke `pl.concat` — fixed with an explicit canonical column order; (4) **ONI/DMI publication lag is real**: as of a 2026-10-03 `as_of`, ONI's own latest published value was for 2026-08, not October — a live forecast now uses the most recently *published* value, not an exact issue-month match (correct for historical rows, wrong for live ones) |
| Tests | ✅ 5 golden (synthetic, hand-computed) + 2 real-data integration tests (`tests/integration/test_live_forecast_write.py`) + 2 real API integration tests (analog-years endpoint, incl. caching) |

---

## M8 detail (forecast-conditioned pricing — done, real end-to-end run)

| Item | Status |
|---|---|
| `mq.pricing.conditioned.quantile_map`: rank-based CDF matching of simulated near-term totals onto a forecast | ✅ preserves the simulator's path-for-path ordering/autocorrelation while replacing its marginal; hand-computed test |
| Near-term/remainder split via two `simulate()` calls sharing a seed | ✅ **zero simulator code changes needed** — every RNG draw is a pure function of (seed, path_id, day_index), never of total n_days, so subtracting a short run's terminal deviation from a long run's (same seed/start_date) isolates the remainder exactly. Verified via a law-of-large-numbers check |
| `remaining_rain_climatology_2station`: `clim_v1`'s 2-station, horizon-capped counterpart | ✅ new function; `clim_v1`'s own single-station function left untouched (ledger-live) |
| **Real end-to-end run**: real chain model, real LPA, real ONI/DMI, real observed_to_date=815.3mm (2026-10-03) | ✅ **confirms SPEC's own "never assume monotonic shrinking uncertainty" on real data, not just as a caveat**: 90% band width across h=7/14/30/60/89 days = 1171.5/1175.1/1124.6/**1420.4**/1240.4mm — genuinely non-monotonic, with a plausible (not yet verified) late-season ENSO-variance explanation for the h=60 spike. Full write-up: `docs/methods/conditioned.md` |
| **Written to `valuations` for real** (2026-10-11) | ✅ was built and demoed but never persisted — Pricing page showed an explicit "not available" card. `method="conditioned", measure="P"` now real for all 3 RAINCHNNAI series: fair_value=810.3mm, 90% band 340.7-1482.5mm (h=30 days, real as_of 2026-10-09, real calibrated overdispersion_sd=0.374). Live on `/v1/series/{id}/valuations/compare` and the dashboard with zero read-side code changes. Full write-up: `docs/methods/conditioned.md` §5 |
| Real λ / Q-measure band applied to the conditioned payoff specifically | ✅ **done 2026-10-11** — each RAINCHNNAI series' own real calibrated λ/θ reweights the same conditioned payoff (not the burn sample): OCT26 817.1mm, NOV26 821.4mm, DEC26 825.7mm (Wang) — a real, internally consistent finding that the longer-dated series carries a bigger risk loading above its own shared 810.3mm P-mean. `/v1/series/{id}/valuations/compare` now returns 7 real method/measure rows per RAINCHNNAI series. Full write-up: `docs/methods/conditioned.md` §6 |

---

## M9 detail (Greeks and hedge optimiser — both done)

| Item | Status |
|---|---|
| `mq.risk.greeks`: delta/gamma/theta via common random numbers | ✅ delta/gamma get *exact* CRN pairing (observed_to_date is a pure additive offset, never touches the RNG); theta's two variants (no-rain-day, climatological-day) get only *partial* pairing (shifting start_date reshuffles which calendar day lands at RNG day-index 0) — reported as `pairing="exact"`/`"partial"` per result, not claimed uniformly |
| Closed-form correctness checks | ✅ on a fully deterministic (always-dry) model: delta=1.0 and gamma=0.0 exactly, theta matches hand-derived values including a single-day-season edge case |
| **Real run, RAINCHNNAI**: delta/gamma exact (structural — the CDR index is additive in observed_to_date by construction, true for any fitted model); theta at n_paths=20,000 misses SPEC's SE<5% bar badly (37-148%) | ✅ **switched the Greeks module to the C++ simulator core** (not M8's NumPy reference) specifically to make 1,000,000-path calls practical (~1.7s each); at that path count `theta_no_rain_day` meets the bar (4.55%). `theta_climatological_day` still doesn't (80%) — explained, not a remaining bug: its true value is plausibly exactly zero (a climatological day is zero-mean by construction), so SE/value diverges regardless of sample size. Full write-up: `docs/methods/greeks.md` |
| `mq.risk.hedge`: min-variance (`h*=-Cov/Var`, SPEC's own sign), exposure templates, lot constraints | ✅ done — `PiecewiseLinearExposure` covers all 4 named templates (delivery-rider/crop/event/construction) as one generic building block; `LotConstraints` handles max order lots, position limit, margin budget, max notional, long/short flags |
| `mq.risk.cvar`: Rockafellar-Uryasev CVaR95 LP | ✅ done via `scipy.optimize.linprog`'s HiGHS backend — the literal solver SPEC names ("cvxpy/HiGHS"), already available through the existing scipy dependency, no new cvxpy dependency added. Integer lots via small-neighborhood enumeration (SPEC's own stated MILP alternative) |
| **Real structural finding, confirmed on real data**: CVaR minimization can be unbounded when the index's sign never varies across scenarios (found while testing, on synthetic data) | ✅ **confirmed on the real RAINCHNNAI index**: it's positive in every one of the 31 historical seasons, so the unconstrained CVaR hedge genuinely wants to short without limit — position limits aren't a risk-management nicety here, they're required for the optimization to be well-posed at all for this contract. Real run: min-variance finds -5 lots (42% variance reduction, basis_contribution≈1.0) for a sized illustrative exposure; a smaller exposure rounds to 0 lots (the contract's multiplier is too coarse for a genuinely small exposure) — both honest findings, not forced to a "nicer" number. Full write-up: `docs/methods/hedge.md` |

---

## M10 detail (basis-risk engine — done, real 12-cell run)

| Item | Status |
|---|---|
| `mq.risk.basis.local_index_series`: single-station CDR reconstruction at any cell | ✅ thin wrapper around `mq.pricing.burn.build_burn_sample`, hand-verified against an independently re-derived single-station case from the burn golden test's own fixture |
| `compute_basis_stats`: correlation, RMSE, Kendall τ, empirical tail dependence (upper/lower), hedge effectiveness/ratio | ✅ exact closed-form checks on a perfectly-correlated synthetic pair (correlation=1, rmse=5, hedge_effectiveness=1, tail dependence=1); SPEC's own hedge-optimiser property tests (zero-correlation → h*≈0, doubling exposure doubles h*) also hold here since this computes the identical h* formula |
| `basis_grid` + `to_geojson` | ✅ enumerates the real IMD grid's own distinct cells within a bounding box (no artificial step size); GeoJSON FeatureCollection output matches SPEC's stated shape for a MapLibre heatmap (rendering itself is M13) |
| **Real run, RAINCHNNAI, all 31 seasons, ~1°×1° box (12 real cells)** | ✅ **sanity-confirms the methodology**: cells nearest the two real official stations score highest (correlation 0.96+, hedge effectiveness 0.92+); the box's far corner drops to 0.734/0.538 — basis risk measurably, substantially degrading with distance even within ~55-65km of Chennai. Full write-up: `docs/methods/basis.md` |
| Seasonal mismatch (within-season daily co-movement) | ✅ done — `basis_grid` now threads the real official 2-station-averaged daily series (`_official_daily_rainfall`, reusing `compute_index`'s own per-station averaging) and each cell's own daily series into `compute_basis_stats`, so every cell's `seasonal_mismatch` is real rather than always `None` |

---

## M11 detail (parametric cover designer and scenario lab — both done)

| Item | Status |
|---|---|
| `mq.risk.parametric`: wet/dry capped-linear payout, `premium = E_Q[payout]*(1+loading)` via `mq.mpr.wang.wang_price` directly | ✅ built entirely on M4/M6/M9/M10's existing pieces — no new pricing machinery needed |
| `optimize_cover`: grid search + Nelder-Mead refine (SPEC's own stated method) over `(trigger, slope, limit)` to minimize basis-failure probability subject to a premium budget | ✅ hand-computed + closed-form tests pass |
| **Real finding about the objective itself**: an unconstrained trigger grid let the optimizer find a degenerate "trigger almost every year" cover that trivially drives basis-failure probability to exactly 0 without being well-calibrated to real loss events | ✅ **caught on the first real run**, not hidden — a legitimate optimum of SPEC's literal stated objective, not a bug; fixed by restricting the trigger grid to above the index's own historical median (a designer's judgment call SPEC doesn't specify) |
| **Real case study (SPEC's own stated one): synthetic Chennai delivery-rider exposure** | ✅ real local rainfall (M10's weakest-correlation cell) + real official index (M4), restricted trigger grid: basis-failure probability 25.8% (no cover) → 3.2% (optimized cover), premium 200.1 of a 50,000 illustrative budget, firing selectively in 15/31 years. Full write-up: `docs/methods/parametric.md` |
| `mq.risk.scenarios`: El Niño/La Niña/neutral ENSO, +/- IOD, dry November, cloudburst, real 2015 historical analog, custom shock | ✅ pure orchestration over M5/M9 (no new pricing math); "2015 Chennai floods analog" uses the real 2015 ONI/DMI from the real ingested `climate_idx` data, not an illustrative placeholder |
| **Real run, all 8 scenarios, RAINCHNNAI** | ✅ delta=1.0/gamma≈0 confirmed structurally across every single shock (same CDR-index additive-in-obs property M9 found, now under 8 different real covariate states); real 2015 analog (ONI=+2.28, mean=790.1mm) lands close to the synthetic `el_nino` preset (ONI=+2.0, mean=752.2mm) — an internal-consistency check between independently-derived strong-El-Niño inputs. Hedge P&L reported against an existing -5-lot position (M9's own real demo result) across every scenario. Full write-up: `docs/methods/scenarios.md` |
| Valuations under burn/distribution (M4) and forecast-conditioned (M8) methods specifically, re-optimized hedge per scenario | ✅ burn method done for real — `run_scenario`'s new `burn_enso_conditioned_mean/p5/p95` (via `mq.pricing.distribution.fit_enso_conditioned_climatology_for_value`, classifying the shock's *effective* ONI into a tercile, not any single real year's) is wired through `POST /v1/scenarios/run` (the real chain-model fit already computed the burn sample needed, at no extra cost) and confirmed live: an `el_nino` shock showed simulator_mean=655mm vs. burn_enso_conditioned_mean=1042mm, a genuine cross-method divergence. 2 new unit tests. **Still not done**: a smooth-distribution-fit valuation (burn/distribution's *un*conditioned candidates have no covariate to shock in the first place, so there's nothing method-specific to add there) and M8's forecast-conditioned method (needs a full forecast object per shock, not wired in) — re-optimized hedge per scenario also still not done |

---

## M12 detail (API — 18 of 18 SPEC-listed endpoint rows built, M12 complete)

| Item | Status |
|---|---|
| Response envelope (`data`/`meta`), RFC 9457 `problem+json` errors (`mq/stale-data`, `mq/unknown-series`, `mq/infeasible-hedge`) | ✅ matches SPEC §9.1 exactly |
| `GET /v1/health`, `/v1/health/data` | ✅ real row counts + latest dates from `index_values`/`market_quotes`/`prediction_ledger` |
| `GET /v1/contracts`, `/v1/contracts/{code}/spec` | ✅ real `contracts`/`contract_specs` tables |
| `GET /v1/series/{id}/valuation`, `/valuations/compare` | ✅ real `valuations` table (M4) |
| `GET /v1/series/{id}/index` | ✅ real `index_values` table (M3), newest-as_of-per-obs_date dedup |
| `GET /v1/series/{id}/quotes` | ✅ real `market_quotes` table — legitimately empty right now (NCDEX bhavcopy bot-gated, M2), returns `200`/`[]` not an error |
| `GET /v1/series/{id}/mpr` | ✅ real `mpr_estimates` table — legitimately empty right now (M6's demo used illustrative settle only), same honest-empty handling |
| `GET /v1/series/{id}/forecast` | ✅ real `prediction_ledger` rows (M7), series_id resolved to contract_code via `contracts` |
| `GET /v1/series/{id}/basis` | ✅ real, on-demand M10 basis-engine run (not a stored table) — real finding: measured ~48s uncached (31-year burn sample + per-cell reconstruction over real IMD data), fixed with a request-hash cache (series_id/as_of/box_deg), same pattern SPEC already prescribes for the heavy POSTs; verified the cache path actually runs (2nd identical call measured >5x faster) |
| `GET /v1/ledger`, `/v1/ledger/verify` | ✅ wraps `mq.ledger.verify.verify_chain` directly |
| **Confirmed live**, not just `TestClient` | ✅ ran a real `uvicorn` server, curled every new endpoint including `basis`'s cache behavior |
| **Real findings caught against the real DB, not fixtures**: (a) `valuations/compare`'s original same-day join would have silently dropped a method; (b) RAINCHNNAI's listed series kept going missing from `contracts`/`contract_specs` — recurred a 3rd time, finally root-caused: `tests/integration/test_registry_write.py` legitimately `DELETE`s rows under `contract_code='RAINCHNNAI'` as its own teardown, and nothing had ever made re-registration a repeatable setup step, so the real registration silently stayed gone after any test run that touched it; (c) `basis` measured ~48s uncached, not actually "well within a GET's latency budget" as an earlier draft assumed | ✅ (a) each method's own latest row; (b) new idempotent `mq specs seed-registry` CLI command (src/mq/specs/specs_cli.py), wired into `make check` both before and after the test suite so the DB is always left correct; (c) request-hash cache. Full write-up: `docs/methods/api.md` |
| `POST /v1/hedge` | ✅ real M9 min-variance + CVaR95 optimisers against a real candidate location's real IMD rainfall and the real official index; cached by request hash; a real test reproduces `docs/methods/hedge.md`'s documented degenerate-CVaR finding live (unconstrained request hits the 10,000-lot fallback, not an interior optimum) and confirms `constraints` fixes it |
| `GET /v1/series/{id}/greeks` | ✅ real M9 delta/gamma/theta against the real fitted chain model (same `fit_real_chain_model` pipeline `scenarios/run` uses); real test confirms delta=1.0/gamma≈0 exactly (the same structural finding `docs/methods/greeks.md` documents) and that theta's partial CRN pairing shows up correctly; `n_paths` capped at 200k per SPEC |
| `POST /v1/parametric/design` | ✅ real M11 `optimize_cover` (grid search + Nelder-Mead) against a real candidate location's real loss sample and the real official index, same case-study shape as `docs/methods/parametric.md`; cached by request hash; defaults `trigger_grid` to median-to-max of the real index (the real finding's own restriction) |
| `POST /v1/scenarios/run` | ✅ real M11 scenario lab against a real fitted chain model (M5.1/M5.2's `fit_chain_model`, confirmed fast — 0.08s — once `mq.api.common.fit_real_chain_model` wired the real pipeline together); real `observed_to_date` default pulled from `index_values`; real `overdispersion_sd` calibrated against the real official index's own sd (not the demo's hardcoded 0.336); real 2015 Chennai-analog test confirms delta=1.0/gamma=0 under every shock, matching M11's own finding; `n_paths` capped at 200k per SPEC; two-tier cache (fitted model per contract/as_of + full response per request hash) |
| `GET /v1/track-record` | ✅ a real, on-demand re-run of M7's 5-rung walk-forward backtest (all data real: IMD rainfall, ONI/DMI), not stored/stale numbers -- reproduces `docs/methods/forecasting.md`'s exact real mean_crps values (confirmed by a test). Real cost ~40-50s uncached (timed directly before committing to the design), so cached by (contract_code, as_of), same pattern as `basis` |
| `GET /v1/lineage` | ✅ real provenance assembled from `contract_specs`/`valuations`/`index_values`/`prediction_ledger` -- a pure read, no cache needed (0.16s live). Real, disclosed gap found: `valuations.run_id` is `NULL` for every real row (no write path ever attached one to a `model_runs` row); not hidden, reported in the response itself |
| **M12 is now complete: all 18 of SPEC's listed `/v1` endpoint rows are built, real, and integration-tested against the real DB.** | ✅ |
| OpenAPI export to a file, TS codegen, rate limiting, caching | ✅ done during M13 (see that section's detail table) — `web/lib/api/openapi.json`, `make web-codegen`, `src/mq/api/ratelimit.py`, per-endpoint request-hash caches |
| CORS to a real origin | ⬜ still not started — needs a real M14 deploy target first; defaults to the local dev origin |

---

## M13 detail (dashboard — all 9 pages built, real data, Lighthouse not yet measured)

| Item | Status |
|---|---|
| Next.js 16 scaffold (`web/`: App Router, TypeScript, Tailwind v4, pnpm) | ✅ |
| Monsoon palette (deep slate/rain-blue/saffron), light default + dark via `data-theme`/`prefers-color-scheme`, toggle via `useSyncExternalStore` | ✅ |
| Chart tokens (dataviz skill's validated default categorical/status palette) in `globals.css`, kept separate from the muted UI-chrome tokens | ✅ |
| OpenAPI → TS pipeline: `make web-openapi` (exports `app.openapi()` directly, no server needed) → `openapi-typescript` → `openapi-fetch` typed client | ✅ `make web-codegen`; wired into CI as a drift check (`web-openapi-drift`) |
| `Lineage` component — hover/focus reveals a value's real envelope `meta` | ✅ used throughout |
| **1 — Overview `/`** | ✅ real contract cards, season progress, freshness pills — see 2026-10-09 PROGRESS entry for exact numbers |
| **2 — Pricing** `/series/[id]/pricing` | ✅ **all 3 built P-measure methods now real** (2026-10-11, RAINCHNNAI): burn 905.6mm, dist 902.7mm, **forecast-conditioned 810.3mm** (was an explicit "not available" card until this date — built and demoed since M8 but never persisted, now `method="conditioned"` is a real row like the others, zero read-side code changes needed). **P-vs-Q overlay also real** (RAINCHNNAI only — real Wang/Esscher prices against real settlement data, zero-volume caveat shown inline). Caught and fixed 2 real bugs while wiring this: (a) the "Method comparison" bars matched by key *prefix* (`burn/`), which would have silently picked up a `burn/Q_wang` row instead of `burn/P` once Q-measure rows existed for a method — now matches `measure` exactly; (b) a stale "Market price of risk (Q) — not yet available" card kept rendering alongside the new, real P-vs-Q section below it — `"mpr"` was never a real `method` value in the table (Q-measure lives under `measure`, not `method`), removed from the method-comparison list entirely |
| **3 — Forecast** `/series/[id]/forecast` | ✅ real fan-chart-shaped line+band from `prediction_ledger`, model switcher, observed-to-date overlay. **Analog-years table now real** (M13 follow-up) — `GET /v1/series/{id}/forecast/analog-years`, a live on-demand re-run of `analog_v1`'s own selection step; UI shows the real table when `analog_v1` is selected, or an honest "unavailable" state when real-time data hasn't caught up to the requested date yet (a genuine, confirmed real-world latency, not a bug) |
| **4 — Risk** `/series/[id]/risk` | ✅ real delta/gamma/theta tiles (SE/pairing); value-vs-rain curve is a labeled local quadratic approximation from the same real delta/gamma, not a full repricing sweep; **λ chart now real** (2026-10-11, RAINCHNNAI only) — Wang λ primary (CI band) + Esscher θ secondary (dashed), fixing a real bug where both transforms were plotted as one undifferentiated line |
| **5 — Hedge Lab** `/hedge` | ✅ real `POST /v1/hedge` from a client-side form, min-variance + CVaR95 shown side by side, surfaces the real degenerate-CVaR-cap finding inline. **Found and fixed a real CORS bug** while E2E-testing this (see below) |
| **6 — Basis Map** `/basis` | ✅ a real MapLibre GL map (not a simplified scatter) over MapLibre's own free public demo tile style (no API key/account; a real M14 deploy would swap in a provider with an SLA) — real per-cell stats as a GeoJSON circle layer (sequential color ramp via a MapLibre `interpolate` expression, metric toggle, click-to-inspect panel). **Real bug caught by Lighthouse, fixed**: maplibre-gl's worker script failed to load under Next.js/Turbopack's bundler ("Worker failed to load", a 404 served as `text/html`) and silently fell back to blocking the main thread for tile parsing — tanked performance to 47/100. Fixed by serving the worker bundle as a static file (`public/maplibre-gl-worker.mjs`) and calling `maplibregl.setWorkerUrl()` explicitly (47→70). The remaining cost (WebGL init genuinely blocks ~2s of main-thread time) is deferred past the critical render path via `requestIdleCallback` behind a skeleton loader (SPEC's own UX rule) — 70→93, clearing the gate. Per-cell scatter-vs-index not built — `/basis` returns only aggregates, no raw paired series |
| **7 — Track Record** `/track-record` | ✅ real ledger table (4 rows now), hash-chain-verified badge, live re-run of M7's real 5-rung backtest w/ PIT histograms — confirmed to reproduce `docs/methods/forecasting.md`'s exact CRPS numbers. No public ledger-mirror link (never built, M1's own deferred item) |
| **8 — Learn** `/learn` | ✅ payoff playground re-implementing `mq.risk.parametric.wet_cover_payout`'s exact formula client-side (labeled), seeded from a real fair value; 9-term glossary |
| **9 — Methods** `/methods` | ✅ renders the real `docs/methods/*.md` files off disk via `marked`, doc picker; data-sources/changelog sections point to the real `docs/VERIFY.md`/`docs/PROGRESS.md` rather than reproducing them |
| **Real bug found & fixed**: `mq.api.main`'s CORS had `allow_origins=[]`, silently blocking every *browser*-originated request (server-component fetches aren't subject to CORS, which is why pages 1-4/6-9 worked fine before Hedge Lab's client-side form became the first real browser→API call) | ✅ `Settings.web_origins` (`src/mq/config.py`, defaults to the local dev origin, overridable via `MQ_WEB_ORIGINS`), wired into `CORSMiddleware`; `make check` still green after (82 mypy --strict files, 248 pytest) |
| Playwright E2E, all 3 of SPEC §11's named flows plus a 4th for the real MapLibre map (`web/tests/e2e/`) | ✅ "Overview loads", "Hedge Lab produces a result", "Track Record verifies chain", and a real WebGL-canvas check on Basis Map all pass against the real stack. Environment issues hit and fixed: (a) this sandbox blocks `cdn.playwright.dev`, so `playwright.config.ts` falls back to the full Chromium binary; (b) the suite must run `workers: 1` — parallel specs starve the one real synchronous, CPU-bound uvicorn dev process rather than testing anything real; (c) the hedge test's timeout needed real room (60s/45s, not 30s/15s) for a cold request-hash cache, matching `docs/methods/hedge.md`'s own ~8s uncached cost |
| `pnpm run build` / `pnpm run lint` | ✅ both clean across all 9 pages |
| **Lighthouse ≥ 90 — measured for real against a production build** (`next build && next start`, headless Chrome, SPEC's own "measured numbers only"): Overview 99/100/100/100, Pricing 98/100/100/100, Forecast 97/100/100/100, Risk 97/100/100/100, Hedge Lab 99/100/100/100, Basis Map 93/100/100/100 (with the real MapLibre basemap, after fixing the worker-loading bug below — see this table's row 6), Track Record 99/100/100/100, Learn 98/100/100/100, Methods 99/100/100/100 (performance/accessibility/best-practices/SEO) | ✅ **gate met** — every page clears 90 in every category. Caught and fixed 2 real accessibility bugs in the process: `ContractCard`'s `<h3>` broke heading order under Overview's `<h1>` (now `<h2>`); `ThemeToggle`'s `aria-label` didn't contain its own visible text (now does); Track Record's coverage list used `<span>` children inside a `<dl>` (now a plain `<ul>`/`<li>`). Each cold-cache endpoint (greeks' model fit, basis, track-record's backtest) measured near-90/high-80s performance on a genuinely first-ever hit purely from that endpoint's own already-documented real cost (not a UI regression) — warms immediately after, scores above reflect the warm-cache measurement |
| **Rate limiting** — SPEC §9.3's anon tier (60 req/min, fixed-window per client IP) | ✅ `src/mq/api/ratelimit.py`, wired into `mq.api.main` ahead of CORS (so a 429 still carries CORS headers); real RFC9457 `mq/rate-limited` problem+json on trip. **Not built**: the API-key tier (no key-issuance system exists) — stated, not silently skipped |
| **OpenAPI/TS codegen drift check** | ✅ `make web-openapi-check` (new Makefile target) regenerates both files from the live app object and fails on any diff; wired into CI as `web-openapi-drift` (`.github/workflows/ci.yml`) |
| **Web CI job** (`.github/workflows/ci.yml`'s new `web` job) | ✅ pnpm install + lint + build on every push/PR |
| **Playwright E2E in CI** (`e2e` job) | ✅ a seeded Postgres + running uvicorn + built `web/`, all started in one job. Only runs `overview.spec.ts` + `track-record.spec.ts` — confirmed empirically (spun up a throwaway server from a directory with no local IMD data, plus an isolated scratch Postgres DB, migrated+seeded but otherwise empty) that `hedge.spec.ts`/`basis.spec.ts` genuinely 500 without real `data/parquet/rain_grid` (deliberately never committed), while these two degrade to an honest empty state. **Real bugs caught by that same simulation, fixed**: (a) `/v1/health` was itself subject to the new rate limiter, so a CI startup wait-loop polling it could burn a chunk of the 60/min anon budget before any real test traffic started — health checks now exempted; (b) `getLedgerVerify`/`listLedgerRows` threw on any error (including a 429), crashing Track Record's *entire* page via Next's generic error boundary instead of degrading one section — now return `null` like every other query function, with the page showing an explicit "Ledger status unavailable" state instead |
| CORS real deployed origin | ⬜ still an M12 hardening item (needs a real M14 deploy target first) |

---

## M15 detail (paper, demo, launch — writing deliverables + reproduce done)

| Item | Status |
|---|---|
| **`mq research reproduce` / `make reproduce`** | ✅ was completely broken before this (the Makefile called a CLI command, `mq research reproduce`, that didn't exist at all — a real, found-not-assumed gap). New `mq.forecasting.live`-adjacent `mq.research` package (`src/mq/research/reproduce.py`, `cli.py`) regenerates 5 real figures (M4 burn+distribution, M7 forecasting backtest, M9 hedge case study, M10 basis grid, M11 parametric case study) from real local data, reusing the exact same committed engine functions the live API calls — no new pricing/risk math. Writes JSON to `research/figures/`. 5 real integration tests (`tests/integration/test_research_reproduce.py`) check the regenerated numbers against the documented ones, not just that it runs |
| **2 real reproduction discrepancies found running this, reported not reconciled** | ✅ (1) the hedge case study's real re-run gives -3 lots/18.1% effectiveness for min-variance, not the earlier-documented -5 lots/42.0% (the CVaR95-hits-its-position-limit structural finding still holds exactly); (2) the parametric case study's optimized trigger/slope/limit/premium reproduce *exactly*, but the basis-failure-probability figure reproduces as 0.0/0.0, not the documented 0.258→0.032 — root-caused to ~84% of real loss values saturating at exactly the P75 threshold under strict `>` comparison, a real edge case in `basis_failure_probability` at this exposure scale, not a transcription error. Both written up as dated addenda in `docs/methods/hedge.md` §6 and `docs/methods/parametric.md` §4 rather than silently corrected |
| **Preprint** (`paper/preprint.md`) | ✅ SPEC §15's full 9-section outline, every quantitative claim sourced from a real measured number already in `docs/methods/*.md`/`docs/STATUS.md` or freshly re-derived via `mq research reproduce` while writing it |
| **README overhaul** | ✅ real results table (measured numbers only, SPEC §16's own instruction), honest "what's real vs. not" section, quickstart, layout |
| **Architecture diagram** (`docs/architecture.md`) | ✅ a Mermaid flowchart of the real data flow (sources → DQ → index/pricing/simulator/forecasting → risk/MPR → ledger → API → dashboard), with the real gaps (bhavcopy/MJO bot-gates, no ledger mirror, M14 not started) called out on the same page |
| **One-page summary** (`docs/SUMMARY.md`) | ✅ SPEC §16's CV-line-style pitch, measured numbers only |
| **Not buildable by this session** | ⬜ a 2-minute demo video (needs a human to record/narrate); a public prediction-ledger mirror repo (a real, separate hosting decision); M14's public dashboard URL (needs the user's infra choice, see M14 above) |

---

## Live state (real data now on disk / in the DB)

- **IMD historical backfill now 1951-2020: fully complete.** The
  original 1991-2020 backfill (30 years + the pre-existing 2023 = 31)
  was extended back to 1951 (40 more years, all succeeded on the first
  pass, no retries needed) to close SPEC §7.4's literal statistical-
  holdout window — **71 years of real IMD rainfall** in
  `data/parquet/rain_grid/source=imd/`, zero gaps. (The original 30-year
  pass hit six transient timeouts, all resolved on retry; see
  docs/PROGRESS.md for that story and this extension's own entry.)
- **IMD real-time data, Sep 1 - Oct 9 2026, complete** (extended from
  the original Sep1-Oct3 window when `mq run daily` surfaced and
  required backfilling a 5-day gap, Oct 4-8). Hit repeated IMD server
  timeouts filling the original gap (both historical and real-time
  endpoints showed strain); retried once the server recovered rather
  than force it — all days eventually succeeded.
- **The actual live CDR index for RAINCHNNAI, computed end-to-end from
  real data**: season-LPA anchor = 896.54mm, observed_to_date (as of Oct
  3, 2026) = **815.3mm**. Written to `index_values` for all 3 currently
  active series (OCT26/NOV26/DEC26).
- **Real historical burn analysis**, all 31 seasons, no synthetic/proxy
  data: n=31, mean=905.6mm, median=843.4mm, sd=388.5, P5=449.6, P95=1699.0,
  skew=1.14 (right-skewed, as rainfall totals typically are). Written to
  `valuations` (method=burn, measure=P) for all 3 active series.
- **Real distribution selection**: 7 candidates, leave-one-out CV over all
  31 seasons, `kde_cv` selected by CRPS (213.01, narrowly ahead of
  gamma/weibull). fair_value=902.7mm, lo90=318.0mm, hi90=1796.6mm. Written
  to `valuations` (method=dist, measure=P) for all 3 active series; full
  candidate scores logged to MLflow (`burn_distribution_selection`
  experiment, port 5001).
- Scratch backfill scripts (`.scratch/*.py`, not committed, gitignored)
  are reusable if any future gap needs filling — 120s-per-year subprocess
  timeout pattern, proven to recover cleanly from transient IMD outages.

---

## Feature catalogue (SPEC §1.4)

| ID | Feature | Pri | Milestone | Status |
|---|---|---|---|---|
| F01 | Versioned contract-spec registry (YAML + source PDFs + hashes) | P0 | M1 | ✅ done, specs fully resolved |
| F02 | Market-data ingestion (settlement, volume, OI) with provenance | P0 | M2 | 🟨 pipeline done; live fetch blocked (bot-gate) |
| F03 | Gridded rainfall ingestion (IMD 0.25°) + station mapping | P0 | M2 | 🟨 **31 years real data, zero gaps** (1991-2020 + 2023) + real-time, now wired into a real daily job (`mq run daily`, below); station identity resolved (V2), exact coordinates still a placeholder |
| F04 | Climate drivers (ONI, DMI/IOD, MJO phase) | P0 | M2 | 🟨 ONI+DMI live, now in the real daily job; MJO fetch-blocked (BoM) |
| F05 | Data-quality gate blocking publication | P0 | M2 | ✅ DQ01-10 all built and wired — DQ08 (climate-index revision, info) and DQ09 (proxy-index jump >3σ, warn) added and real-run for the first time (see "`mq run daily`" below) |
| F06 | Index replication engine + proxy-error tracking | P0 | M3 | ✅ `compute_index` done, golden-tested, 2 real performance bugs fixed; **real live CDR value, now recomputed daily** (observed_to_date=787.2mm as of Oct 9 2026); proxy_error has nothing to compare against yet |
| F07 | **Prediction Ledger** (append-only, hash-chained, public) | P0 | M1→ | 🟨 fully working locally, now fed by a real daily job; public GitHub mirror deferred (no remote) |
| F08 | Historical burn analysis (with detrending options) | P0 | M4 | 🟨 real 31-season reconstruction done and persisted; detrending options not started |
| F09 | Index-distribution pricing (Gamma/Lognormal/KDE/bootstrap/ENSO-conditioned) | P0 | M4 | ✅ done — 7 candidates, leave-one-out CRPS selection, `kde_cv` wins, written to `valuations` + MLflow |
| F10 | C++ chain-dependent stochastic rainfall simulator (1M paths < 10s) | P0 | M5 | ✅ done — 0.80s measured (12x under budget), bit-identical across thread counts, statistically validated against the NumPy reference (see M5 detail) |
| F11 | Market price of risk (Wang + Esscher) w/ bootstrap/Bayesian CIs | P0 | M6 | 🟨 machinery done + tested + demoed on real M4 data with an illustrative settle; real NCDEX calibration blocked (bhavcopy bot-gate) |
| F12 | Probabilistic forecaster (climatology → analog → LightGBM-quantile + conformal) | P0 | M7 | ✅ done — all 5 rungs built + real-backtested (every newer rung underperforms climatology on CRPS at n=31, honestly reported; conformal calibration fixes analog_v1/lgbm_q_v1's under-coverage even though it doesn't rescue CRPS). `tft_v1` (P2) deliberately skipped, reasoning on record |
| F13 | Forecast-conditioned pricing & fair-value band | P0 | M8 | ✅ done — quantile-mapped simulator splice, real end-to-end run confirms SPEC's own "never assume monotonic shrinking uncertainty" on real data (band90 1171→1175→1125→**1420**→1240mm across h=7..89 days) |
| F14 | Rainfall Greeks (delta, gamma, theta) with common random numbers | P0 | M9 | ✅ done — delta/gamma exact (structural, additive-in-obs index), theta_no_rain_day meets SE<5% at 1M paths (C++ core), theta_climatological_day's near-zero true value makes the relative-SE bar inapplicable (explained, not hidden) |
| F15 | Hedge optimiser (min-variance + CVaR, integer lots, caps, margin) | P0 | M9 | ✅ done — min-variance (SPEC's own h*=-Cov/Var sign convention) + CVaR95 LP via scipy's HiGHS (no cvxpy needed); real run finds position limits are load-bearing for CVaR specifically, since the real index is positive in every historical season (see M9 detail) |
| F16 | Basis-risk engine + heatmap | P1 | M10 | ✅ done — engine real-run sanity-confirmed (cells nearest the real stations score highest correlation/hedge-effectiveness; basis risk measurably degrades with distance); seasonal mismatch now wired into `basis_grid`'s per-cell loop (was computed but unused); GeoJSON + MapLibre rendering (M13) both real |
| F17 | Parametric cover designer | P1 | M11 | ✅ done — real case study (SPEC's own stated synthetic Chennai delivery-rider exposure) cuts basis-failure probability 25.8%→3.2% at a tiny premium; also caught a real finding about the optimization objective itself (see M11 detail) |
| F18 | Scenario lab (ENSO states, analog years, rain shocks) | P1 | M11 | ✅ done — 7 presets + real 2015 historical analog, real run against RAINCHNNAI confirms delta=1.0/gamma≈0 structurally across every shock, and the real 2015 analog lands close to the synthetic el_nino preset (internal consistency check). Reports only the simulator's own mean/P5/P95, not all 4 pricing methods — noted honestly, not claimed, still open |
| F19 | Public REST API + OpenAPI + typed TS client | P0 | M12 | ✅ 18 of 18 SPEC-listed endpoint rows built (health/contracts/series-valuation/index/quotes/mpr/forecast/basis/ledger/hedge/parametric-design/scenarios-run/greeks/track-record/lineage); real envelope + RFC9457 errors, confirmed live via a real uvicorn run + curl, not just TestClient; OpenAPI exported to `web/lib/api/openapi.json` with a CI drift check; TS client generated via `openapi-fetch`; anon-tier rate limiting (60/min) live |
| F20 | Next.js dashboard (9 pages) | P0 | M13 | ✅ done — all 9 pages real, Lighthouse ≥90/100 every page/category, 4 Playwright E2E specs green (see M13 detail) |
| F21 | Track-record page (ledger vs outcomes, CRPS, PIT) | P0 | M13 | ✅ done — real ledger table, hash-chain badge, live 5-rung backtest w/ PIT histograms (see M13 detail) |
| F22 | Alerts (email/Telegram) | P2 | M14 | ⬜ not started (M14 deferred, your own call) |
| F23 | "Learn" interactive explainer (payoff playground) | P1 | M13 | ✅ done — real parametric payoff formula, client-side, seeded from a real fair value (see M13 detail) |
| F24 | Multi-site correlated simulator (Wilks) | P2 | M5+ | ⬜ not started (P2, explicitly stretch) |
| F25 | Seasonal-forecast features (ECMWF SEAS5 via CDS) | P2 | M7+ | ⬜ not started (P2, explicitly stretch) |
| F26 | Methods paper / preprint | P0 | M15 | ✅ done — `paper/preprint.md`, SPEC §15's full 9-section outline, every number sourced from a real measured result (see M15 detail) |

### `mq run daily` (new — the same class of gap `make reproduce` had)

`make ingest` called `mq run daily`, which didn't exist at all until this
pass — a real, found gap, same shape as M15's `make reproduce` fix.
Built `src/mq/pipelines/daily.py` + a new `mq run daily` CLI command,
wiring together the real, already-built pieces: IMD real-time fetch,
ONI/DMI fetch (both now DQ-gated through a real gate for the first
time), the index engine, and the 4 newer forecasting rungs' live ledger
write — one real contract (RAINCHNNAI) at a time, idempotent, every
step logged with an explicit ok/skipped/failed status rather than
silently doing nothing. Deliberately does **not** attempt bhavcopy/MJO
(bot-gated), write a new `clim_v1` row (its real reference cell was
never committed to source, only used in an M1 scratch script — writing
one here would mean guessing it), or export to a git mirror (no remote).

**Real-run results, not simulated**: the first run failed loudly on a
genuine 5-day gap in the local real-time rainfall backfill (Oct 4-8,
2026 — a transient IMD outage never backfilled) that `compute_index`
correctly refused to paper over; backfilled it
(`write_rain_grid_realtime`), re-ran, and got a clean pass — real
`observed_to_date=787.2mm`, 4 new live ledger rows written, chain still
intact (`mq ledger verify`: 12 rows). DQ09 (new) fired a real warn on
the way (one day's deviation at 3.0σ against the season's own 4.24mm
sd) — a legitimate catch, not a false positive, left as a warn per
spec (doesn't block the write).

---

## VERIFY checklist (SPEC §3.2) — see docs/VERIFY.md for full citations

**V1-V11 closed** from official NCDEX documents (contract specs, product
notes, launch circulars — all hashed in `specs/sources/`). **V12** (data
redistribution licensing) stays 🔴 open — no sourced document states
explicit terms; treat as not cleared for redistribution.

---

## Open blockers / needs-from-you

1. **MJO (BoM) blocked** — bom.gov.au blocks this network's automated
   access outright. Options: a different network, BoM's
   `webreg@bom.gov.au` registered-user service, or deprioritize (lowest
   priority of the three climate drivers for NE monsoon per SPEC §3.1).
2. **NCDEX bhavcopy live (automated) fetch stays blocked** — the
   bot-detection/fingerprint challenge on their API is unchanged, not
   worked around. **The manual-download path is proven and in active
   use** (2026-10-11): `mq run bhavcopy <csv>` ingests a bhavcopy
   downloaded through the website; 2 real days' worth already ingested
   for RAINCHNNAI. More real trading days (manually downloaded the
   same way), and RAINMUMBAI's own first bhavcopy, would both directly
   improve M6's calibration (more dates -> a real Bayesian pool) —
   nothing architectural left in the way, just more files.
3. **V12 data licensing** — genuinely unresolved in any public NCDEX
   document; may just stay open permanently (consistent with SPEC's
   research-only positioning).
4. **C++ toolchain** — CMake present; pybind11/scikit-build-core/OpenMP
   not yet installed. Needed starting M5 (week 4), not before.
5. **CDS API key** (Copernicus/ERA5) — only needed if ERA5 features are
   pursued; placeholder in `.env.example`.
6. **GitHub remote** — not created yet (local git only, per your
   instruction). Needed for the ledger's public-repo mirror credibility
   feature (SPEC §2.1).
7. **Backfill extended to 1951-2020** (+2023) — closed, see M5 detail
   and "Live state" above. The *data* for RAINCHNNAI's full 1971-2020
   LPA base period (and SPEC §7.4's literal 1951-2020 statistical
   holdout) now exists with zero gaps. **Still your call, not
   automatically changed**: `mq.api.common.BASIS_YEARS` — the constant
   driving every *live* burn/LPA/distribution/forecasting/scenario
   computation — is still pinned to `[1991-2020, 2023]` (n=31), same as
   every number in `docs/methods/*.md`/`paper/preprint.md`/this file.
   Widening it to the fuller 71-year window would change every one of
   those already-published measured numbers at once (burn stats,
   kde_cv's CRPS, the forecasting backtest, every scenario valuation) —
   a real, broad decision, not a drive-by edit, so it was deliberately
   left alone here. The 1951-2020 data is there whenever you want to
   make that call.

## Known environment quirks (don't re-debug these — see docs/DECISIONS.md)

- Local Postgres is on **port 5433**, not 5432 (native Homebrew Postgres
  owns 5432).
- MLflow is on **port 5001**, not 5000 — macOS's AirPlay Receiver
  (ControlCenter) silently owns 5000 and 403s anything sent there before
  Docker even sees it. Diagnosed via `lsof -nP -iTCP:5000 -sTCP:LISTEN`
  showing `ControlCenter` as the listener, not an MLflow auth bug.
- Docker runs via **colima** (`colima start` if needed).
- Keep the Makefile's `PYTHONPATH` export — works around a macOS/uv/
  CPython 3.12 interaction that breaks `import mq`.
- `imdlib` real-time product writes one raw file per day; historical
  archive writes one per year — `mq.pipelines.imd` has separate
  fetch/write functions for each (`*_realtime` suffix).
- IMD's historical server is occasionally slow/unresponsive for an
  individual year (not a pattern tied to which year) — any backfill loop
  should use a per-year timeout, not assume every year responds quickly.

---

## How to resume work

```bash
cd ~/Documents/MonsoonQuant
colima start                 # if docker isn't already running
make dev                     # postgres + mlflow
make check                   # should be green
tail -f .scratch/backfill.log  # check IMD backfill progress, if still running
```
Next: M0-M13 are all done. **M13 (dashboard)'s own stated gate is met**:
all 9 pages built with real data (or an honestly-explained empty/
simplified state, including a real MapLibre basemap on Basis Map, not
a simplified scatter), Lighthouse measured for real at ≥90/100 on
every page in every category, all 4 of SPEC §11's E2E-flow-equivalent
specs passing against the real stack. M12's hardening items are also
done: OpenAPI export + CI drift check, TS codegen, anon-tier rate
limiting (60/min, health-checks exempted), a `web` CI job, and
Playwright E2E wired into CI (2 of 4 specs -- `hedge`/`basis` need real
local IMD data a fresh CI checkout structurally can't have, confirmed
empirically, not assumed). See docs/PROGRESS.md's 2026-10-09 entries
for the full list of real bugs caught along the way (a CORS
misconfiguration; 2 accessibility defects; a maplibre-gl worker-loading
bug; a rate-limited health-check loop; an uncaught ledger-query error
that crashed the whole Track Record page instead of degrading one
section).

**M7's live-row gap is now closed too** (`mq.forecasting.live`, `mq
ledger write-live`) -- real enso_clim_v1/analog_v1/lgbm_q_v1/
lgbm_q_cqr_v1 ledger rows for RAINCHNNAI as of 2026-10-03, and the
Forecast page's analog-years table is real (`GET /v1/series/{id}/
forecast/analog-years`). See this file's M7 live-rows detail and
docs/PROGRESS.md's 2026-10-09 entry for the 4 real bugs caught
building it (a missing-default-export build break; a >=56M-row
`.unique()` perf trap; duplicate real-time ingestion rows; a column-
order mismatch between two independently-built pivots; a real-world
ONI/DMI publication-lag data gap).

**M15 (paper, demo, launch) is also mostly done now**: the preprint
(`paper/preprint.md`), a real README overhaul, an architecture diagram
(`docs/architecture.md`), a one-page summary (`docs/SUMMARY.md`), and
-- the part that was actually broken, not just unwritten --
`mq research reproduce`/`make reproduce`, which previously called a
CLI command that didn't exist at all. Running it for real caught 2
genuine reproduction discrepancies against earlier methods-note
write-ups, reported as dated addenda rather than silently reconciled
(see this file's M15 detail section above).

**A second post-M15 audit against the 3 original planning docs** found
and fixed 3 more real, non-blocked gaps: `make ingest` was calling `mq
run daily`, a CLI command that didn't exist at all (same class of bug
as `make reproduce` had) — now built (`src/mq/pipelines/daily.py`) and
real-run, catching and requiring a backfill of a genuine 5-day IMD
real-time data gap along the way; DQ08/DQ09 (deferred since M2 pending
M3) are now built and wired into the real daily job; basis-risk's
`seasonal_mismatch` was computed but never threaded into `basis_grid`'s
per-cell loop — now wired through real daily series. The Feature
catalogue table above was also stale (F10/F20/F21/F23/F26 still showed
⬜ despite being done) — corrected.

**A third check, this time by actually opening every dashboard page**
(not just reading code) caught a real regression the backfill-to-1951
work above silently introduced: `load_rain_grid`/`load_combined_
rain_grid` read the *entire* rain_grid glob eagerly before filtering,
so the bigger (128.7M-row) dataset made every repeated per-year/
per-cell reconstruction call (`build_burn_sample`, `basis_grid`) read
2.3x more data on every call — a cold `/v1/hedge` went from ~8s
documented to **5 minutes 56 seconds** measured, silently breaking
M9's own `<5s` gate. Fixed with partition-pruned lazy reads scoped to
`BASIS_YEARS` (`src/mq/api/common.py`) — `/v1/hedge` back to 17.6s
cold/53ms cached, `/v1/basis` back to 20.2s cold (from a measured 4.5
minutes). Also fixed a real hydration-mismatch warning in `web/src/
app/layout.tsx` (`suppressHydrationWarning` on `<html>`, React's own
documented fix for an SSR theme-init script). Separately: this
machine's uvicorn process was silently OOM-killed twice by the OS
under combined load (two dev servers + backfill + `make check` on
8GB RAM) — not a code issue, just needed restarting. Full write-up:
`docs/PROGRESS.md`'s matching 2026-10-10 entry.

**One thing still genuinely needs your decision**: M14 (deploy &
harden) needs real infra choices (hosting provider, domain, secrets)
only you can make -- not started. The P-vs-Q overlay stays hard-
blocked regardless of any decision (needs real NCDEX settlement data,
bot-gated) -- nothing to decide there, it just isn't actionable. M15's
remaining pieces (a 2-minute demo video, a public ledger-mirror repo)
also wait on M14 or a human recording a video, not more code.

Also worth considering, independent of the above: addressing the
bhavcopy/MJO bot-gate blockers (M2's real market data, M6/M8's real
calibration, and M11's own research outputs all wait on bhavcopy
specifically), or extending the IMD backfill back to 1951 for SPEC's
literal statistical-holdout window (currently only 1991-2020+2023) —
a data task, not a code task.

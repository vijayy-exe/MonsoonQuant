# MonsoonQuant — Agent instructions

Spec: docs/SPEC.md (this master file — copied from the original build spec).
Read §0 and the current milestone before coding. Status/tracker: docs/STATUS.md.

## Where things stand (26 December 2026)
M0 to M13 and M15's paper are built. The README has the results and docs/CORRECTIONS.md the
mistakes fixed on 26 December 2026. Do not bring back the old "short without limit" finding:
it was a bug. docs/STATUS.md and docs/PROGRESS.md are dated logs with older numbers.

- History is 1951 to 2025 (`mq.api.common.BASIS_YEARS`). Changing it changes every published number.
- Each contract month is priced to its own expiry (`mq.index.settlement`).
- A positive hedge position is a purchase. CVaR needs a futures price.
- The public page is `web/components/site`, built by `pnpm build:site` from `web/lib/snapshot.json`.
  Only derived results go in that file, never rainfall grids or exchange prices (VERIFY V12).
  Rebuild it with `mq research snapshot`.
- `web/lib/engine` must match Python and C++ (`tests/unit/test_browser_engine.py`).
- NCDEX and BoM block automated downloads. That is policy, not something to work around.

## Loop
plan → failing test → implement → `make check` → PROGRESS.md entry → conventional commit

## Never
- compute or display a number outside the engines
- read data without the as_of-aware `mq.io` layer
- modify raw files, ledger rows, or golden expected values without asking
- guess any VERIFY item (see docs/VERIFY.md)
- add paid services or >50 MB deps without asking

## Commands
make bootstrap | make check | make test-golden | make bench | make dev | mq --help

## Layout
src/mq/{specs,io,pipelines,index,pricing,mpr,forecasting,risk,ledger,api} · core/ (C++) · web/ · research/

## Local dev gotchas
- Postgres runs in docker-compose on **host port 5433**, not 5432 — a native
  Homebrew `postgresql@15` service already owns 5432 on this machine. Don't
  touch that service; don't move this project back to 5432 without checking.
- Docker runtime is **colima** (`colima start`), not Docker Desktop (not
  installed). `docker compose` needs colima running first.
- MLflow runs on **host port 5001**, not 5000 — macOS's AirPlay Receiver
  (ControlCenter) owns 5000 by default and silently 403s anything sent
  there before Docker even sees it.
- macOS + uv quirk: `uv run` sets the editable-install `.pth` file's
  UF_HIDDEN flag, which CPython 3.12's site.py silently skips, breaking
  `import mq`. The Makefile exports `PYTHONPATH=$(CURDIR)/src` to sidestep it
  entirely — don't remove that export. CI (Linux) is unaffected. See
  docs/DECISIONS.md.

## Style
Python: typed, ruff, mypy --strict on core pkgs, pure functions for maths, Polars.
C++: C++20, clang-format, no allocation in hot loops, Philox RNG.
TS: strict, generated API types only, no `any`.

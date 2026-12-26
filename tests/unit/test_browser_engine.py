"""The browser runs the same simulator and hedge as Python and C++.

Node runs the TypeScript directly (it strips types from version 22.6)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import mq_core_sim as core
import numpy as np
import pytest

from mq.risk.cvar import empirical_cvar, minimize_cvar_hedge
from mq.risk.hedge import LotConstraints, min_variance_hedge

ENGINE = Path("web/lib/engine").resolve()
NODE = shutil.which("node")


def _node_version() -> tuple[int, ...]:
    if NODE is None:
        return (0,)
    text = subprocess.run([NODE, "--version"], capture_output=True, text=True, check=True).stdout
    return tuple(int(part) for part in text.strip().lstrip("v").split("."))


pytestmark = pytest.mark.skipif(_node_version() < (22, 6), reason="needs node 22.6 or later")


def _node(script: str, payload: Any) -> Any:
    done = subprocess.run(
        [
            str(NODE),
            "--experimental-strip-types",
            "--no-warnings",
            "--input-type=module",
            "-e",
            script,
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


READ = "import fs from 'node:fs'; const x = JSON.parse(fs.readFileSync(0, 'utf8'));"


@pytest.mark.parametrize("seed", [0, 42, 2**32 + 7, 2**52 + 123])
@pytest.mark.parametrize(("shape", "spread"), [(0.45, 0.3), (1.7, 0.0)])
def test_every_simulated_season_matches_the_cpp_core(
    seed: int, shape: float, spread: float
) -> None:
    days = 122
    t = np.arange(days)
    p01 = (0.25 + 0.15 * np.sin(t / 20)).tolist()
    p11 = (0.55 + 0.2 * np.sin(t / 25)).tolist()
    amount = (12 + 8 * np.sin(t / 30)).tolist()
    lpa = [5.0] * days

    params = core.SimParams()
    params.p01, params.p11, params.mean_amt, params.lpa_mm = p01, p11, amount, lpa
    params.shape, params.overdispersion_sd = shape, spread
    request = core.SimRequest()
    request.n_paths, request.n_days, request.seed = 500, days, seed
    expected = np.asarray(core.simulate(params, request).seasonal_total_mm)

    got = _node(
        f"import {{ simulateTotals }} from '{ENGINE}/simulate.ts'; {READ}"
        "console.log(JSON.stringify([...simulateTotals(x.p, x.seed, 500)]))",
        {
            "p": {
                "p01": p01,
                "p11": p11,
                "meanAmt": amount,
                "lpa": lpa,
                "shape": shape,
                "overdispersion": spread,
            },
            "seed": seed,
        },
    )
    # log, cos and pow can differ in the last bit between maths libraries
    np.testing.assert_allclose(got, expected, rtol=1e-11)


def test_the_hedge_matches_python() -> None:
    rng = np.random.default_rng(21)
    for _ in range(12):
        index = rng.gamma(8.0, 110.0, size=75)
        local = index * rng.normal(1.0, 0.12, size=75)
        sign = rng.choice([-1.0, 1.0])
        loss = np.clip(sign * (local - 880.0), 0.0, 700.0) * float(rng.uniform(300, 3000))
        price = float(rng.uniform(800, 1000))
        limit = LotConstraints(max_order_lots=200)
        py_var = min_variance_hedge(loss, index, multiplier=50.0, constraints=limit)
        py_tail = minimize_cvar_hedge(
            loss, index, multiplier=50.0, futures_price=price, constraints=limit
        )
        js = _node(
            f"import * as h from '{ENGINE}/hedge.ts'; {READ}"
            "const v = h.minVarianceLots(x.loss, x.index, 50, 200);"
            "const c = h.minCvarLots(x.loss, x.index, 50, x.price, 200);"
            "console.log(JSON.stringify({v, c,"
            " cvar: h.cvar(h.hedgedLosses(x.loss, x.index, c, 50, x.price)),"
            " none: h.cvar(x.loss)}))",
            {"loss": loss.tolist(), "index": index.tolist(), "price": price},
        )
        assert js["v"] == py_var.lots
        assert js["none"] == pytest.approx(empirical_cvar(loss, 0.95))
        assert js["cvar"] == pytest.approx(py_tail.cvar_95, rel=1e-9)

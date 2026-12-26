"""CVaR hedge optimisation, the tail risk half of SPEC §7.9's hedge optimiser.

Finds the position that makes the average of the worst 5% of outcomes as small
as possible, by the Rockafellar and Uryasev linear program, solved with HiGHS
through scipy.

With L the weather loss, X the index at settlement, F the futures price and q
the position in rupees per mm (positive = buy, see `mq.risk.hedge`):

    minimise    z + 1 / ((1 - alpha) N) * sum(u_i)
    subject to  u_i >= L_i - q (X_i - F) - z,   u_i >= 0,   q_min <= q <= q_max

At the optimum z is the VaR and the objective is the CVaR.

**F has to be there.** Until 26 Dec 2026 this module left it out and scored a
position at q * X, as if the hedger were paid the whole index instead of the
difference from the price they traded at. The rain index is always positive, so
under that error a bigger position always looked better, and the project reported
"the optimal hedge is unlimited, because the index has never been negative" as a
finding about this market. It was a finding about the bug. With F included, some
seasons settle above the price and some below, a bigger position hurts in one of
them, and the problem has an ordinary interior answer. See docs/methods/hedge.md.

Lots are whole numbers. The continuous problem is solved once and the exact
empirical CVaR is then followed downhill, lot by lot, to the best whole number.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linprog

from mq.risk.hedge import LotConstraints


@dataclass(frozen=True)
class CvarHedgeReport:
    h_star: float  # continuous LP optimum, rupees per mm. Positive = buy
    lots: int  # positive = buy, negative = sell
    h_realized: float
    cvar_95: float  # CVaR of the realized (integer-lot) hedged loss
    do_nothing_cvar_95: float
    var_95: float


def empirical_cvar(losses: np.ndarray, alpha: float) -> float:
    """CVaR_alpha via the empirical mean of the worst (1-alpha) fraction
    of scenarios -- used both for the "do-nothing" baseline and to
    evaluate any candidate integer-lot position directly (exact, no LP
    re-solve needed per candidate)."""
    n_tail = max(1, round((1 - alpha) * len(losses)))
    worst = np.sort(losses)[-n_tail:]
    return float(np.mean(worst))


def minimize_cvar_hedge(
    exposure: np.ndarray,
    index: np.ndarray,
    *,
    multiplier: float,
    futures_price: float,
    alpha: float = 0.95,
    constraints: LotConstraints | None = None,
) -> CvarHedgeReport:
    if len(exposure) != len(index):
        raise ValueError("exposure and index must have the same length")
    n = len(exposure)
    if n < 2:
        raise ValueError("need at least 2 scenarios")
    constraints = constraints or LotConstraints()
    move = index - futures_price  # what one rupee per mm of long position earns
    min_lots, max_lots = constraints.lot_bounds()
    h_min, h_max = min_lots * multiplier, max_lots * multiplier

    # variables z = [h, zeta, u_1..u_N]
    n_vars = 2 + n
    c = np.zeros(n_vars)
    c[1] = 1.0
    c[2:] = 1.0 / ((1 - alpha) * n)

    # u_i >= L_i - h*move_i - zeta  <=>  -h*move_i - zeta - u_i <= -L_i
    A_ub = np.zeros((n, n_vars))
    A_ub[:, 0] = -move
    A_ub[:, 1] = -1.0
    for i in range(n):
        A_ub[i, 2 + i] = -1.0
    b_ub = -exposure

    bounds = [(h_min, h_max), (None, None)] + [(0, None)] * n

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not result.success or result.x is None:
        raise RuntimeError(f"CVaR LP failed to solve: {result.message}")
    h_star = float(result.x[0])

    def realised(lots: int) -> float:
        return empirical_cvar(exposure - lots * multiplier * move, alpha)

    # The LP counts a fraction of a season in the tail and the empirical CVaR a whole
    # number, so their best positions can be several lots apart. The empirical CVaR is
    # convex in the position, so stepping until it stops falling finds the best lot.
    best_lots = round(h_star / multiplier) if multiplier != 0 else 0
    best_lots = max(min_lots, min(max_lots, best_lots))
    best_cvar = realised(best_lots)
    for step in (1, -1):
        while min_lots <= best_lots + step <= max_lots:
            cvar = realised(best_lots + step)
            if cvar >= best_cvar:
                break
            best_lots, best_cvar = best_lots + step, cvar

    h_realized = best_lots * multiplier
    hedged_losses = exposure - h_realized * move
    var_95 = float(np.quantile(hedged_losses, alpha))

    return CvarHedgeReport(
        h_star=h_star,
        lots=best_lots,
        h_realized=h_realized,
        cvar_95=best_cvar,
        do_nothing_cvar_95=empirical_cvar(exposure, alpha),
        var_95=var_95,
    )

/**
 * The hedge calculator, in the browser. Mirrors mq.risk.hedge and mq.risk.cvar, and
 * tests/unit/test_browser_engine.py compares the two.
 *
 * Positive lots mean buy, negative lots mean sell. A position earns
 * lots x multiplier x (settlement - price).
 */

export type Shape = { start: number; full: number };

/** Loss for a season of `mm` rain, against a location whose normal season is `normal`. */
export function lossAt(shape: Shape, normal: number, maxLoss: number, mm: number): number {
  const a = shape.start * normal;
  const b = shape.full * normal;
  return maxLoss * Math.min(1, Math.max(0, (mm - a) / (b - a)));
}

const mean = (x: number[]) => x.reduce((a, b) => a + b, 0) / x.length;

/** Average of the worst (1 - alpha) share of losses. */
export function cvar(losses: number[], alpha = 0.95): number {
  const k = Math.max(1, Math.round((1 - alpha) * losses.length));
  return mean([...losses].sort((a, b) => b - a).slice(0, k));
}

export function hedgedLosses(loss: number[], index: number[], lots: number, mult: number, price: number) {
  return loss.map((l, i) => l - lots * mult * (index[i] - price));
}

export function minVarianceLots(loss: number[], index: number[], mult: number, maxLots: number) {
  const ml = mean(loss);
  const mx = mean(index);
  let cov = 0;
  let varx = 0;
  for (let i = 0; i < loss.length; i++) {
    cov += (loss[i] - ml) * (index[i] - mx);
    varx += (index[i] - mx) ** 2;
  }
  const lots = Math.round(varx === 0 ? 0 : cov / varx / mult);
  return Math.max(-maxLots, Math.min(maxLots, lots));
}

/** The whole number of lots with the smallest average loss in the worst 5% of seasons. */
export function minCvarLots(loss: number[], index: number[], mult: number, price: number, maxLots: number) {
  // CVaR is convex in the position, so the best whole lot is found by ternary search.
  let lo = -maxLots;
  let hi = maxLots;
  const f = (q: number) => cvar(hedgedLosses(loss, index, q, mult, price));
  while (hi - lo > 6) {
    const a = lo + Math.floor((hi - lo) / 3);
    const b = hi - Math.floor((hi - lo) / 3);
    if (f(a) <= f(b)) hi = b;
    else lo = a;
  }
  let best = lo;
  for (let q = lo; q <= hi; q++) if (f(q) < f(best)) best = q;
  return best;
}

export function sd(x: number[]): number {
  const m = mean(x);
  return Math.sqrt(x.reduce((a, b) => a + (b - m) ** 2, 0) / (x.length - 1));
}
